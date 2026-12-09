import io
import json
import hashlib
import zipfile
import stat
from fractions import Fraction
import pytest
from aetherlab import Workspace,ScientificMetadata
from aetherlab.activities import compute
from aetherlab.catalog import search
from aetherlab.bundles import export,verify
from aetherlab.canonical import canonical,digest,loads
from aetherlab.previews import numeric_array,arrow_table

def test_golden_metadata_identity():
    assert digest(b"abc")=="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    obj={"z":9007199254740993,"a":-0.0,"name":"Ω"}
    expected='{"a":-0.0,"name":"Ω","z":9007199254740993}'.encode("utf-8")
    assert canonical(obj)==expected==canonical(dict(reversed(list(obj.items()))))
    assert hashlib.sha256(expected).hexdigest()==digest(canonical(obj))
    assert loads(expected)==obj
    with pytest.raises(ValueError):ScientificMetadata(schema_version=True)

def test_independent_rational_reference_and_rng():
    import numpy as np
    v=[-2,-1,0,1,2];m=sum(map(Fraction,v))/len(v)
    pop=sum((Fraction(i)-m)**2 for i in v)/len(v)
    result=compute("summary",{"values":v})
    assert result["mean"]==float(m) and result["population_variance"]==float(pop)
    assert compute("summary",{"values":[4]})["sample_variance"] is None
    assert compute("summary",{"values":[4,4]})["sample_variance"]==0
    with pytest.raises((ValueError,FloatingPointError)):compute("summary",{"values":[1e308,1e308]})
    with pytest.raises(ValueError):compute("summary",{"values":[float("inf")]})
    x=[0,1,2,3,4];y=[1,3,5,7,9]
    slope=(len(x)*sum(a*b for a,b in zip(x,y))-sum(x)*sum(y))/Fraction(len(x)*sum(a*a for a in x)-sum(x)**2)
    intercept=(sum(y)-slope*sum(x))/len(x)
    fit=compute("least_squares",{"x":x,"y":y})
    assert fit["coefficients"]==pytest.approx([float(intercept),float(slope)],abs=1e-12)
    assert fit["residuals"]==pytest.approx([0]*5,abs=1e-12)
    assert fit["sse"]==pytest.approx(0,abs=1e-12)
    actual=compute("normal_sample",{"seed":17,"n":16})["values"]
    expected=np.random.Generator(np.random.PCG64(17)).standard_normal(16).tolist()
    assert actual==expected and actual!=compute("normal_sample",{"seed":18,"n":16})["values"]

def test_catalog_facets_and_exact_snapshot(tmp_path):
    with Workspace.open(tmp_path) as lab:
        p=lab.create_project("p").id
        a=lab.import_stream(p,io.BytesIO(b"abc"),"a",metadata=ScientificMetadata(title="α Beta",license="MIT",extension={"search_preview":"explicit preview"}))
        b=lab.import_stream(p,io.BytesIO(b"def"),"b",metadata=ScientificMetadata(title="α Beta"))
        assert [x["id"] for x in search(lab,p,"preview",license="MIT")["items"]]==[a.id]
        assert [x["id"] for x in search(lab,p,a.id)["items"]]==[a.id]
        assert len(search(lab,p,"α")["items"])==2
        assert len(search(lab,p,"' OR 1=1 --")["items"])==0
        today=lab.db.execute("SELECT body FROM receipts LIMIT 1").fetchone()[0]
        date=loads(today)["imported_at"][:10]
        assert len(search(lab,p,imported_from=date,imported_to=date)["items"])==2
        (lab.blobs/b.ref.raw_digest).unlink()
        assert [x["id"] for x in search(lab,p,status="missing")["items"]]==[b.id]
        assert [x["id"] for x in search(lab,p,status="present_unchecked")["items"]]==[a.id]

def test_archive_tamper_duplicate_and_symlink(tmp_path):
    with Workspace.open(tmp_path/"lab") as lab:
        p=lab.create_project("p").id;a=lab.import_stream(p,io.BytesIO(b"abc"),"a")
        good=tmp_path/"good.zip";export(lab,p,good)
        with zipfile.ZipFile(good) as z:
            files={name:z.read(name) for name in z.namelist()}
        manifest=json.loads(files["manifest.json"])
        for name,expected in manifest["files"].items():
            assert len(files[name])==expected["size"] and hashlib.sha256(files[name]).hexdigest()==expected["sha256"]
        bad=tmp_path/"tampered.zip"
        with zipfile.ZipFile(bad,"w") as z:
            for name,data in files.items():z.writestr(name,b"abd" if name.startswith("blobs/") else data)
        assert verify(bad)["status"]!="verified_integrity"
        duplicate=tmp_path/"duplicate.zip"
        with zipfile.ZipFile(duplicate,"w") as z:
            for name,data in files.items():z.writestr(name,data)
            with pytest.warns(UserWarning):z.writestr("manifest.json",files["manifest.json"])
        assert verify(duplicate)["status"]!="verified_integrity"
        link=tmp_path/"link.zip"
        with zipfile.ZipFile(link,"w") as z:
            for name,data in files.items():
                info=zipfile.ZipInfo(name)
                if name.startswith("blobs/"):info.create_system=3;info.external_attr=(stat.S_IFLNK|0o777)<<16
                z.writestr(info,data)
        assert verify(link)["status"]!="verified_integrity"

def test_malformed_binary_headers():
    with pytest.raises(ValueError):arrow_table(b"not parquet","parquet")
    with pytest.raises(ValueError):arrow_table(b"PAR1"+b"\x00"*4+b"\xff"*4+b"PAR1","parquet")
    with pytest.raises(ValueError):numeric_array(b"not npy")
