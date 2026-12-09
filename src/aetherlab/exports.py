"""Explicit CSV normalization to typed Arrow, original bytes retained."""
import csv
import io
from decimal import Decimal
from .previews import TableSpec,csv_table,_cell,ROWS
from .contracts import ScientificMetadata
from .workspace import uid, now

def normalize_csv(lab,project,id,spec):
    import pyarrow as pa
    original=lab.artifact(project,id)
    if original.ref.format!="csv":raise ValueError("CSV source required")
    data=lab.read_artifact(project,id);spec=TableSpec.model_validate(spec)
    # Validate all rows, types and bounds before creating derived bytes.
    summary=csv_table(data,spec,0)
    kinds={"string":pa.string(),"int64":pa.int64(),"float64":pa.float64(),"bool":pa.bool_()}
    fields=[pa.field(c.name,pa.decimal128(38,c.scale) if c.kind=="decimal" else kinds[c.kind]) for c in spec.columns]
    schema=pa.schema(fields,metadata={b"aetherlab":b"table/v1"})
    out=pa.BufferOutputStream();reader=csv.reader(io.StringIO(data.decode(spec.encoding),newline=""),delimiter=spec.delimiter,strict=True)
    next(reader)
    cols=[[] for _ in fields];count=0;nbytes=0
    with pa.ipc.new_file(out,schema) as writer:
        def flush():
            nonlocal cols,nbytes
            if not cols[0]:return
            b=pa.RecordBatch.from_arrays([pa.array(v,type=f.type) for v,f in zip(cols,fields)],schema=schema)
            nbytes+=b.nbytes
            if nbytes>64*1024**2:raise ValueError("decoded normalized table limit")
            writer.write_batch(b);cols=[[] for _ in fields]
        for row in reader:
            for i,(v,c) in enumerate(zip(row,spec.columns)):
                x=_cell(v,c)
                if isinstance(x,dict):x=int(x["int64"]) if "int64" in x else Decimal(x["decimal"])
                cols[i].append(x)
            count+=1
            if count%1024==0:flush()
        flush()
    if count!=summary["row_count"]:raise ValueError("row count changed")
    payload=out.getvalue().to_pybytes()
    from .catalog import add_edge
    aid=uid()
    with lab.transaction():
        derived=lab.import_stream(project,io.BytesIO(payload),"normalized.arrow","table/v1","arrow",ScientificMetadata(title=original.metadata.title+" (normalized)",unit=original.metadata.unit,extension={"source":id,"table_spec":spec.model_dump(mode="json"),"row_count":count}))
        lab._put(project,"node",aid,{"id":aid,"kind":"activity","label":"CSV normalization","external":False})
        for ref in (id,derived.id):
            if not lab.db.execute("SELECT 1 FROM records WHERE project=? AND kind='node' AND id=?",(project,ref)).fetchone():
                lab._put(project,"node",ref,{"id":ref,"kind":"entity","label":ref[:12],"external":False})
        for s,t in ((id,aid),(aid,derived.id)):add_edge(lab,project,{"source":s,"target":t,"relation":"derives","evidence":"observed"})
        lab._put(project,"normalization",aid,{"id":aid,"source":id,"output":derived.id,"at":now(),"row_count":count,"schema":spec.model_dump(mode="json")})
    return derived
