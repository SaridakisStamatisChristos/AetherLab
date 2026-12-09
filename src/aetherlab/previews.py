"""Inert, bounded previews. Never execute source documents."""
import csv
import io
import math
import struct
from decimal import Decimal, InvalidOperation
from typing import Literal
from pydantic import Field
from .canonical import loads
from .contracts import Record

ROWS=100_000
COLS=128
PREVIEW=8*1024**2
ELEMENTS=1_000_000

class Column(Record):
    name:str=Field(min_length=1,max_length=512)
    kind:Literal["string","int64","decimal","float64","bool"]
    null_token:str|None=None
    scale:int=Field(default=2,ge=0,le=18)

class TableSpec(Record):
    columns:list[Column]=Field(min_length=1,max_length=COLS)
    delimiter:str=Field(default=",",min_length=1,max_length=1)
    encoding:Literal["utf-8","utf-8-sig"]="utf-8-sig"

def _cell(value,col):
    if col.null_token is not None and value==col.null_token: return None
    if col.kind=="string": return value
    if col.kind=="bool":
        if value not in ("true","false"): raise ValueError("invalid bool")
        return value=="true"
    if col.kind=="int64":
        import re
        if not re.fullmatch(r"[+-]?[0-9]+",value): raise ValueError("invalid integer")
        n=int(value)
        if not -2**63<=n<2**63: raise ValueError("int64 range")
        return {"int64":str(n)}
    if col.kind=="decimal":
        try:
            n=Decimal(value)
            if not n.is_finite() or n.adjusted()>37 or n.adjusted()<-100: raise ValueError("decimal range")
            from decimal import localcontext
            with localcontext() as c:
                c.prec=80
                q=n.quantize(Decimal(1).scaleb(-col.scale))
            if q!=n: raise ValueError("decimal scale")
        except InvalidOperation as exc: raise ValueError("invalid decimal") from exc
        return {"decimal":format(q,"f"),"scale":col.scale}
    f=float(value)
    if not math.isfinite(f): raise ValueError("nonfinite float")
    return f

def csv_table(data,spec,limit=100):
    if not 0<=limit<=1000: raise ValueError("preview row limit")
    if len(data)>64*1024**2: raise ValueError("source size")
    names=[c.name for c in spec.columns]
    if len(set(names))!=len(names): raise ValueError("duplicate columns")
    reader=csv.reader(io.StringIO(data.decode(spec.encoding),newline=""),delimiter=spec.delimiter,strict=True)
    if next(reader,None)!=names: raise ValueError("declared columns do not match header")
    rows=[]; count=0; nulls=[0]*len(names)
    for count,row in enumerate(reader,1):
        if count>ROWS: raise ValueError("table row limit")
        if len(row)!=len(names): raise ValueError(f"row {count}: column count")
        cells=[]
        for i,(v,c) in enumerate(zip(row,spec.columns)):
            try: cell=_cell(v,c)
            except (ValueError,OverflowError) as exc: raise ValueError(f"row {count} column {c.name}: {exc}") from exc
            if cell is None: nulls[i]+=1
            cells.append(cell)
        if count<=limit: rows.append({"row_id":count,"cells":cells,"null_mask":[x is None for x in cells]})
    from .canonical import canonical
    canonical(rows)
    return dict(columns=names,rows=rows,row_count=count,null_counts=nulls,truncated=count>limit,declared=True)

def _arrow_cell(v,t):
    import pyarrow as pa
    if v is None: return None
    if pa.types.is_integer(t): return {"integer":str(v),"type":str(t)}
    if pa.types.is_decimal(t): return {"decimal":format(v,"f"),"scale":t.scale}
    if pa.types.is_floating(t) and not math.isfinite(v): raise ValueError("nonfinite value")
    return v

def arrow_table(data,format,limit=100):
    import pyarrow as pa
    import pyarrow.parquet as pq
    if not 0<=limit<=1000: raise ValueError("preview row limit")
    def check_schema(schema):
        if len(schema)>COLS or len(set(schema.names))!=len(schema): raise ValueError("invalid columns")
        if len(schema.serialize())>2*1024**2: raise ValueError("schema size")
        for t in schema.types:
            if not (pa.types.is_integer(t) or pa.types.is_floating(t) or pa.types.is_decimal(t) or pa.types.is_boolean(t) or pa.types.is_string(t)):
                raise ValueError("unsupported Arrow type")
    if format=="parquet":
        if len(data)<12 or data[:4]!=b"PAR1" or data[-4:]!=b"PAR1": raise ValueError("Parquet header")
        footer=struct.unpack("<I",data[-8:-4])[0]
        if footer>2*1024**2 or footer>len(data)-12: raise ValueError("Parquet metadata limit")
        source=pq.ParquetFile(pa.BufferReader(data))
        if source.metadata.num_rows>ROWS: raise ValueError("row limit")
        check_schema(source.schema_arrow)
        if sum(source.metadata.row_group(i).total_byte_size for i in range(source.metadata.num_row_groups))>64*1024**2:
            raise ValueError("decoded table limit")
        batches=source.iter_batches(batch_size=1024)
        schema=source.schema_arrow
    else:
        source=pa.ipc.open_file(pa.BufferReader(data))
        schema=source.schema; check_schema(schema)
        if source.num_record_batches>ROWS: raise ValueError("batch limit")
        batches=(source.get_batch(i) for i in range(source.num_record_batches))
    count=0; rows=[]; nulls=[0]*len(schema); nbytes=0
    for b in batches:
        count0=count; count+=b.num_rows; nbytes+=b.nbytes
        if count>ROWS or nbytes>64*1024**2: raise ValueError("table limit")
        for i,col in enumerate(b.columns):
            nulls[i]+=col.null_count
            if pa.types.is_floating(col.type):
                import pyarrow.compute as pc
                if pc.any(pc.invert(pc.is_finite(col))).as_py(): raise ValueError("nonfinite value")
        for j in range(min(b.num_rows,max(0,limit-count0))):
            cells=[_arrow_cell(b.column(i)[j].as_py(),schema.types[i]) for i in range(len(schema))]
            rows.append({"row_id":count0+j+1,"cells":cells,"null_mask":[x is None for x in cells]})
    from .canonical import canonical
    canonical(rows)
    return dict(columns=schema.names,types=[str(x) for x in schema.types],rows=rows,row_count=count,null_counts=nulls,truncated=count>limit)

def numeric_array(data):
    import numpy as np
    # Inspect NPY header without allocating array. Reject compressed/pickled objects.
    stream=io.BytesIO(data)
    version=np.lib.format.read_magic(stream)
    if version==(1,0): shape,fortran,dtype=np.lib.format.read_array_header_1_0(stream)
    elif version==(2,0): shape,fortran,dtype=np.lib.format.read_array_header_2_0(stream)
    else: raise ValueError("unsupported NPY version")
    if len(shape) not in (1,2) or math.prod(shape)>ELEMENTS or dtype.kind not in "iuf" or dtype.itemsize>8:
        raise ValueError("unsupported array shape or dtype")
    if math.prod(shape)*dtype.itemsize!=len(data)-stream.tell(): raise ValueError("array size mismatch")
    a=np.load(io.BytesIO(data),allow_pickle=False)
    if not np.isfinite(a).all(): raise ValueError("nonfinite array")
    return a

def preview(lab,project,id,limit=100,table_spec=None):
    if not 0<=limit<=1000: raise ValueError("preview limit")
    art=lab.artifact(project,id); data=lab.read_artifact(project,id); f=art.ref.format
    if f=="csv":
        spec=table_spec or art.metadata.extension.get("table_spec")
        if spec is None: return {"kind":"opaque","reason":"explicit CSV schema required"}
        return {"kind":"table",**csv_table(data,TableSpec.model_validate(spec),limit)}
    if f in ("arrow","parquet"): return {"kind":"table",**arrow_table(data,f,limit)}
    if f=="npy":
        a=numeric_array(data)
        vals=a.ravel()[:limit]
        return {"kind":"array","shape":list(a.shape),"dtype":str(a.dtype),"values":[{"integer":str(int(v))} if a.dtype.kind in "iu" else float(v) for v in vals],"truncated":a.size>limit}
    if f in ("text","markdown","svg","html"):
        chunk=data[:PREVIEW//4]
        import codecs
        decoder=codecs.getincrementaldecoder("utf-8")("strict")
        return {"kind":"text","text":decoder.decode(chunk,final=len(chunk)==len(data)),"truncated":len(chunk)<len(data)}
    if f in ("json","ipynb"):
        obj=loads(data)
        if f=="ipynb":
            if not isinstance(obj,dict) or not isinstance(obj.get("cells"),list): raise ValueError("invalid notebook")
            cells=[]
            for c in obj["cells"][:limit]:
                if not isinstance(c,dict): raise ValueError("invalid cell")
                source=c.get("source","")
                if isinstance(source,list) and all(isinstance(x,str) for x in source): source="".join(source)
                if not isinstance(source,str): raise ValueError("invalid cell source")
                cells.append({"cell_type":c.get("cell_type"),"source":source[:8192]})
            return {"kind":"notebook","cells":cells,"truncated":len(obj["cells"])>limit,"executed":False}
        return {"kind":"json","value":obj}
    if f in ("png","jpeg","jpg"):
        from PIL import Image
        with Image.open(io.BytesIO(data)) as im:
            if im.width*im.height>16_000_000: raise ValueError("pixel limit")
            im.verify()
        with Image.open(io.BytesIO(data)) as im:
            im.thumbnail((1200,1200)); buf=io.BytesIO(); im.convert("RGB").save(buf,format="PNG")
            import base64
            return {"kind":"raster","width":im.width,"height":im.height,"png_base64":base64.b64encode(buf.getvalue()).decode("ascii")}
    return {"kind":"opaque","format":f,"size":art.size,"schema_verified":False}
