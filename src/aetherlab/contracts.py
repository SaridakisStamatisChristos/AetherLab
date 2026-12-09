from typing import Annotated, Literal, Any
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator
from .canonical import canonical, digest, loads

Identifier=Annotated[str,StringConstraints(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.:/-]{0,127}$")]
Hash=Annotated[str,StringConstraints(pattern=r"^[0-9a-f]{64}$")]
Status=Literal["not_attempted","blocked","running","completed","failed","cancelled","interrupted","invalid","integrity_error","unsupported"]
class Record(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True,frozen=True,allow_inf_nan=False)
    schema_version: Literal[1]=1
    @field_validator("schema_version", mode="before")
    @classmethod
    def strict_version(cls, v):
        if type(v) is not int or v != 1: raise ValueError("unsupported schema version")
        return v
    def bytes(self): return canonical(self.model_dump(mode="json"))

class Limits(Record):
    artifact_bytes:int=Field(default=64*1024**2,gt=0,le=64*1024**2)
    workspace_bytes:int=Field(default=2*1024**3,gt=0,le=2*1024**3)
    records:int=Field(default=10000,gt=0,le=10000)
    projects:int=Field(default=50,gt=0,le=50)
    edges:int=Field(default=25000,gt=0,le=25000)

class ScientificMetadata(Record):
    title:str=Field(default="",max_length=4096)
    description:str=Field(default="",max_length=32768)
    unit:str|None=None
    quantity_kind:str|None=None
    axes:list[str]=Field(default_factory=list)
    missingness:str|None=None
    origin:Identifier="local"
    license:str|None=None
    tags:list[str]=Field(default_factory=list,max_length=128)
    extension:dict[str,Any]=Field(default_factory=dict)
    @field_validator("extension",mode="before")
    @classmethod
    def strict_extension(cls,value):
        if type(value) is not dict:raise ValueError("extension must be JSON object")
        canonical(value)
        return value

class ArtifactRef(Record):
    format:Identifier
    declared_schema:Identifier
    raw_digest:Hash
    metadata_digest:Hash
    @property
    def semantic_digest(self): return digest(self.bytes())

class ArtifactVersion(Record):
    ref:ArtifactRef
    metadata:ScientificMetadata
    size:int=Field(ge=0,le=64*1024**2)
    @model_validator(mode="after")
    def metadata_identity(self):
        if self.ref.metadata_digest != digest(self.metadata.bytes()): raise ValueError("metadata digest mismatch")
        return self
    @property
    def id(self): return self.ref.semantic_digest

class ProjectRevision(Record):
    id:Identifier
    project_id:Identifier
    parent:Identifier|None=None
    title:str=Field(min_length=1,max_length=4096)
    archived:bool=False
    created_at:str

class Project(Record):
    id:Identifier
    revision:Identifier
    title:str
    archived:bool=False

class ImportReceipt(Record):
    id:Identifier
    project_id:Identifier
    artifact_id:Hash
    source:str
    imported_at:str

class ProtocolRevision(Record):
    id:Identifier
    project_id:Identifier
    parent:Identifier|None=None
    question:str=Field(min_length=1)
    hypotheses:list[str]=Field(default_factory=list)
    method:str=""
    outcome:str=""
    expected_unit:str|None=None
    atol:float=Field(default=1e-12,ge=0)
    rtol:float=Field(default=1e-10,ge=0)
    inclusion:str=""
    exclusion:str=""
    seed_policy:str=""
    limitations:str=""
    frozen:bool=False
    created_at:str

class IntegrityFinding(Record):
    artifact_id:Hash
    integrity:Literal["verified","missing","corrupt"]

class ActivitySpec(Record):
    id:Identifier
    version:Literal["1"]="1"

class ActivityRun(Record):
    id:Identifier
    origin:Identifier
    activity:Identifier
    activity_version:str
    status:Status
    inputs:list[Hash]=Field(default_factory=list)
    outputs:list[Hash]=Field(default_factory=list)
    parameters:dict[str,Any]=Field(default_factory=dict)
    environment:dict[str,str]=Field(default_factory=dict)
    seed:int|None=None
    warnings:list[str]=Field(default_factory=list)
    started_at:str
    finished_at:str|None=None
    evidence:Literal["observed","imported_unverified"]

class Observation(Record):
    id:Identifier
    protocol:Identifier
    logical_unit:Identifier
    value:int|float|str|None
    unit:str|None=None
    missing_reason:str|None=None
    artifact:Hash|None=None
    activity:Identifier|None=None
    acquisition_method:str=""

class EvidenceLink(Record):
    target:Identifier
    relation:Literal["supports","contradicts","context","limitation"]

class Claim(Record):
    id:Identifier
    parent:Identifier|None=None
    statement:str=Field(min_length=1)
    protocol:Identifier
    links:list[EvidenceLink]
    scope:str=""
    status:Literal["draft","under_review","reviewed","superseded","withdrawn"]="draft"
    freshness:Literal["historical_pinned","follow_head"]="historical_pinned"

class ProvenanceEdge(Record):
    source:Identifier
    target:Identifier
    relation:Literal["derives","cites","related","contradicts","same_study"]
    evidence:Literal["observed","imported_unverified","user_declared"]

class CapabilityDescriptor(Record):
    namespace:Identifier
    id:Identifier
    version:Identifier
    input_schemas:list[Identifier]
    output_schemas:list[Identifier]
    documentation:str=""
    kinds:list[Identifier]=Field(default_factory=list)

class ComparisonPolicy(Record):
    atol:float=Field(default=1e-12,ge=0)
    rtol:float=Field(default=1e-10,ge=0)

class ComparisonRecord(Record):
    outcome:Literal["exact_bytes","semantic_match","within_tolerance","mismatch","incomparable","missing","not_attempted"]
    policy:ComparisonPolicy
    failing_indices:list[int]=Field(default_factory=list)
    max_absolute:str|None=None
    max_relative:str|None=None
    reason:str=""

class ReportRevision(Record):
    id:Identifier
    refs:list[Identifier]
    rendered:Hash

class BundleManifest(Record):
    files:dict[str,dict[str,Any]]
    complete:bool

class AuditEvent(Record):
    id:Identifier
    action:Identifier
    target:Identifier
    created_at:str

# Initial portable schema registry. There is deliberately no silent upgrade from
# unknown formats; callers retain the original bytes until an explicit migration
# is implemented and qualified.
def _decode_v1(model,obj):
    return model.model_validate(obj)

SCHEMA_DECODERS={1:_decode_v1}

def decode_record(model,data):
    obj=loads(data)
    if not isinstance(obj,dict):raise ValueError("record object required")
    version=obj.get("schema_version",1)
    if type(version) is not int or version not in SCHEMA_DECODERS:raise ValueError("unsupported record schema; original bytes unchanged")
    return SCHEMA_DECODERS[version](model,obj)
