from __future__ import annotations

import re
import sys
from datetime import date, datetime, time
from decimal import Decimal
from enum import Enum
from typing import Any, ClassVar, Literal, Optional, Union

from pydantic import BaseModel, ConfigDict, Field, RootModel, field_validator


metamodel_version = "None"
version = "None"


class ConfiguredBaseModel(BaseModel):
    model_config = ConfigDict(
        validate_assignment=True,
        validate_default=True,
        extra="forbid",
        arbitrary_types_allowed=True,
        use_enum_values=True,
        strict=False,
    )
    pass


class Collection(str, Enum):
    AddgenePlasmid = "AddgenePlasmid"
    """
    A plasmid from Addgene
    """
    OligoPair = "OligoPair"
    """
    A pair of oligonucleotides for hybridization
    """


class SequenceFileFormat(str, Enum):
    fasta = "fasta"
    genbank = "genbank"
    snapgene = "snapgene"
    embl = "embl"


class AddgeneSequenceType(str, Enum):
    depositor_full = "depositor-full"
    """
    Full sequence of the plasmid submitted by the depositor
    """
    addgene_full = "addgene-full"
    """
    Full sequence of the plasmid performed by Addgene
    """


class GatewayReactionType(str, Enum):
    LR = "LR"
    """
    LR reaction
    """
    BP = "BP"
    """
    BP reaction
    """


class AnnotationTool(str, Enum):
    plannotate = "plannotate"


class AssociatedFileType(str, Enum):
    Sequencing_file = "Sequencing file"
    """
    A file containing sequencing data
    """


class CollectionOptionType(str, Enum):
    OligoPair = "OligoPair"
    """
    A pair of oligonucleotides for hybridization
    """
    AddgenePlasmid = "AddgenePlasmid"
    """
    A plasmid from Addgene
    """


class NamedThing(ConfiguredBaseModel):
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class Sequence(NamedThing):
    """
    Represents a sequence
    """

    id: int = Field(default=..., description="""A unique identifier for a thing""")
    type: Literal["Sequence"] = Field(default="Sequence", description="""Designates the class""")


class TemplateSequence(Sequence):
    """
    Represents a sequence that is part of a template, where the actual sequence content will be determined by the user's actions
    """

    circular: Optional[bool] = Field(default=None, description="""Whether the sequence is circular or linear""")
    primer_design: Optional[str] = Field(
        default=None,
        description="""Can be used to indicate the intended primer design for this sequence in the template""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")
    type: Literal["TemplateSequence"] = Field(default="TemplateSequence", description="""Designates the class""")


class TextFileSequence(Sequence):
    """
    A sequence (may have features) defined by the content of a text file
    """

    sequence_file_format: SequenceFileFormat = Field(default=..., description="""The format of a sequence file""")
    overhang_crick_3prime: Optional[int] = Field(
        default=0,
        description="""Taken from pydna's `dseq::ovhg`An integer describing the length of the crick strand overhang in the 5' of the molecule, or 3' of the crick strand""",
    )
    overhang_watson_3prime: Optional[int] = Field(
        default=0, description="""The equivalent of `overhang_crick_3prime` but for the watson strand"""
    )
    file_content: Optional[str] = Field(default=None)
    id: int = Field(default=..., description="""A unique identifier for a thing""")
    type: Literal["TextFileSequence"] = Field(default="TextFileSequence", description="""Designates the class""")


class ManuallyTypedSequence(Sequence):
    """
    Represents a sequence that is manually typed by the user
    """

    overhang_crick_3prime: Optional[int] = Field(
        default=0,
        description="""Taken from pydna's `dseq::ovhg`An integer describing the length of the crick strand overhang in the 5' of the molecule, or 3' of the crick strand""",
    )
    overhang_watson_3prime: Optional[int] = Field(
        default=0, description="""The equivalent of `overhang_crick_3prime` but for the watson strand"""
    )
    sequence: str = Field(default=..., description="""The sequence of the manually typed sequence""")
    circular: Optional[bool] = Field(default=False, description="""Whether the sequence is circular or linear""")
    id: int = Field(default=..., description="""A unique identifier for a thing""")
    type: Literal["ManuallyTypedSequence"] = Field(
        default="ManuallyTypedSequence", description="""Designates the class"""
    )

    @field_validator("sequence")
    def pattern_sequence(cls, v):
        pattern = re.compile(r"^[acgtACGT]+$")
        if isinstance(v, list):
            for element in v:
                if isinstance(element, str) and not pattern.match(element):
                    err_msg = f"Invalid sequence format: {element}"
                    raise ValueError(err_msg)
        elif isinstance(v, str) and not pattern.match(v):
            err_msg = f"Invalid sequence format: {v}"
            raise ValueError(err_msg)
        return v


class Primer(Sequence):
    """
    An oligonucleotide or primer
    """

    name: Optional[str] = Field(default=None, description="""A human-readable name for a thing""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    sequence: Optional[str] = Field(default=None)
    id: int = Field(default=..., description="""A unique identifier for a thing""")
    type: Literal["Primer"] = Field(default="Primer", description="""Designates the class""")

    @field_validator("sequence")
    def pattern_sequence(cls, v):
        pattern = re.compile(r"^[acgtACGT]+$")
        if isinstance(v, list):
            for element in v:
                if isinstance(element, str) and not pattern.match(element):
                    err_msg = f"Invalid sequence format: {element}"
                    raise ValueError(err_msg)
        elif isinstance(v, str) and not pattern.match(v):
            err_msg = f"Invalid sequence format: {v}"
            raise ValueError(err_msg)
        return v


class SourceInput(ConfiguredBaseModel):
    """
    Represents an input to a source
    """

    type: Literal["SourceInput"] = Field(default="SourceInput", description="""Designates the class""")
    sequence: int = Field(default=..., description="""The input sequence""")


class SequenceCut(ConfiguredBaseModel):
    """
    Represents a cut in a DNA sequence
    """

    cut_watson: int = Field(
        default=...,
        description="""The position of the cut in the watson strand. The cut is made before the base at this position (zero-based), so that cut position 1 cuts after the first base.""",
    )
    overhang: int = Field(
        default=...,
        description="""The length of the overhang that is left after the cut. It can be negative, same meaning as in pydna's `dseq::ovhg` and biopython's `Bio.Restriction.RestrictionType.ovhg`.""",
    )


class RestrictionSequenceCut(SequenceCut):
    """
    Represents a cut in a DNA sequence that is made by a restriction enzyme
    """

    restriction_enzyme: str = Field(default=...)
    cut_watson: int = Field(
        default=...,
        description="""The position of the cut in the watson strand. The cut is made before the base at this position (zero-based), so that cut position 1 cuts after the first base.""",
    )
    overhang: int = Field(
        default=...,
        description="""The length of the overhang that is left after the cut. It can be negative, same meaning as in pydna's `dseq::ovhg` and biopython's `Bio.Restriction.RestrictionType.ovhg`.""",
    )


class Source(NamedThing):
    """
    Represents the source of a sequence
    """

    type: Literal["Source"] = Field(default="Source", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class DatabaseSource(Source):
    """
    Represents the source of a sequence that is identified by a database id
    """

    database_id: int = Field(default=..., description="""The id of an entity in a database""")
    type: Literal["DatabaseSource"] = Field(default="DatabaseSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class CollectionSource(Source):
    """
    Represents a collection of possible sources in a template
    """

    category_id: Optional[str] = Field(
        default=None, description="""The identifier of the category of the part in the template"""
    )
    title: str = Field(default=..., description="""The title of the category""")
    description: Optional[str] = Field(default=None, description="""A description of the category""")
    image: Optional[list[str]] = Field(
        default=None,
        description="""URL and size of the image representing this category. For images with size specification, this is a list with two elements: [url, size].""",
    )
    options: Optional[list[CollectionOption]] = Field(
        default=None, description="""The options available in this category."""
    )
    type: Literal["CollectionSource"] = Field(default="CollectionSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class CollectionOption(ConfiguredBaseModel):
    """
    Represents an option in a collection
    """

    name: str = Field(default=..., description="""A human-readable name for a thing""")
    source: Union[
        Source,
        DatabaseSource,
        CollectionSource,
        ManuallyTypedSource,
        UploadedFileSource,
        RepositoryIdSource,
        SequenceCutSource,
        AssemblySource,
        OligoHybridizationSource,
        PolymeraseExtensionSource,
        AnnotationSource,
        ReverseComplementSource,
        PCRSource,
        LigationSource,
        HomologousRecombinationSource,
        GibsonAssemblySource,
        InFusionSource,
        OverlapExtensionPCRLigationSource,
        InVivoAssemblySource,
        RestrictionAndLigationSource,
        GatewaySource,
        CreLoxRecombinationSource,
        RecombinaseSource,
        CRISPRSource,
        RestrictionEnzymeDigestionSource,
        AddgeneIdSource,
        WekWikGeneIdSource,
        SEVASource,
        BenchlingUrlSource,
        SnapGenePlasmidSource,
        EuroscarfSource,
        IGEMSource,
        OpenDNACollectionsSource,
        NCBISequenceSource,
        GenomeCoordinatesSource,
    ] = Field(default=..., description="""The source of the sequence for this option""")
    info: Optional[CollectionOptionInfo] = Field(
        default=None, description="""Additional information about this option"""
    )


class CollectionOptionInfo(ConfiguredBaseModel):
    """
    Additional information about a collection option
    """

    name: Optional[str] = Field(default=None, description="""A human-readable name for a thing""")
    description: Optional[str] = Field(default=None, description="""A description of the option""")
    type: Optional[CollectionOptionType] = Field(
        default=None,
        description="""The type of the option, this is redundant with the type of the source, and could be removed.""",
    )
    resistance: Optional[str] = Field(default=None, description="""The antibiotic resistance of the plasmid""")
    well: Optional[str] = Field(default=None, description="""The well position in the kit plate""")


class ManuallyTypedSource(Source):
    """
    Represents the source of a sequence that is manually typed by the user
    """

    type: Literal["ManuallyTypedSource"] = Field(default="ManuallyTypedSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class UploadedFileSource(Source):
    """
    Represents the source of a sequence that is uploaded as a file
    """

    sequence_file_format: SequenceFileFormat = Field(default=..., description="""The format of a sequence file""")
    file_name: Optional[str] = Field(default=None, description="""The name of the file""")
    index_in_file: Optional[int] = Field(default=None, description="""The index of the sequence in the file""")
    circularize: Optional[bool] = Field(
        default=None, description="""Whether the sequence should be circularized (FASTA only)"""
    )
    coordinates: Optional[str] = Field(
        default=None,
        description="""If provided, coordinates within the sequence of the file to extract a subsequence""",
    )
    type: Literal["UploadedFileSource"] = Field(default="UploadedFileSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class RepositoryIdSource(Source):
    """
    Represents the source of a sequence that is identified by a repository id
    """

    repository_id: str = Field(default=..., description="""The id of the sequence in the repository""")
    type: Literal["RepositoryIdSource"] = Field(default="RepositoryIdSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class AddgeneIdSource(RepositoryIdSource):
    """
    Represents the source of a sequence that is identified by an Addgene id
    """

    sequence_file_url: Optional[str] = Field(default=None, description="""The URL of a sequence file""")
    addgene_sequence_type: Optional[AddgeneSequenceType] = Field(default=None)
    repository_id: str = Field(default=..., description="""The id of the sequence in the repository""")
    type: Literal["AddgeneIdSource"] = Field(default="AddgeneIdSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")

    @field_validator("sequence_file_url")
    def pattern_sequence_file_url(cls, v):
        pattern = re.compile(
            r"^https?:\/\/(www\.)?[-a-zA-Z0-9@:%._\+~#=]{1,256}\.[a-zA-Z0-9()]{1,6}\b([-a-zA-Z0-9()@:%_\+.~#?&//=]*)$"
        )
        if isinstance(v, list):
            for element in v:
                if isinstance(element, str) and not pattern.match(element):
                    err_msg = f"Invalid sequence_file_url format: {element}"
                    raise ValueError(err_msg)
        elif isinstance(v, str) and not pattern.match(v):
            err_msg = f"Invalid sequence_file_url format: {v}"
            raise ValueError(err_msg)
        return v


class WekWikGeneIdSource(RepositoryIdSource):
    """
    Represents the source of a sequence that is identified by a WeKwikGene id
    """

    sequence_file_url: Optional[str] = Field(default=None, description="""The URL of a sequence file""")
    repository_id: str = Field(default=..., description="""The id of the gene in the WeKwikGene database""")
    type: Literal["WekWikGeneIdSource"] = Field(default="WekWikGeneIdSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")

    @field_validator("sequence_file_url")
    def pattern_sequence_file_url(cls, v):
        pattern = re.compile(
            r"^https?:\/\/(www\.)?[-a-zA-Z0-9@:%._\+~#=]{1,256}\.[a-zA-Z0-9()]{1,6}\b([-a-zA-Z0-9()@:%_\+.~#?&//=]*)$"
        )
        if isinstance(v, list):
            for element in v:
                if isinstance(element, str) and not pattern.match(element):
                    err_msg = f"Invalid sequence_file_url format: {element}"
                    raise ValueError(err_msg)
        elif isinstance(v, str) and not pattern.match(v):
            err_msg = f"Invalid sequence_file_url format: {v}"
            raise ValueError(err_msg)
        return v

    @field_validator("repository_id")
    def pattern_repository_id(cls, v):
        pattern = re.compile(r"^\d+$")
        if isinstance(v, list):
            for element in v:
                if isinstance(element, str) and not pattern.match(element):
                    err_msg = f"Invalid repository_id format: {element}"
                    raise ValueError(err_msg)
        elif isinstance(v, str) and not pattern.match(v):
            err_msg = f"Invalid repository_id format: {v}"
            raise ValueError(err_msg)
        return v


class SEVASource(RepositoryIdSource):
    """
    Represents the source of a sequence that is identified by a SEVA id
    """

    sequence_file_url: Optional[str] = Field(
        default=None,
        description="""The URL of the sequence file, which can refer to a a gb file hosted on the SEVA website or an entry in the NCBI.""",
    )
    repository_id: str = Field(default=..., description="""The SEVA plasmid name""")
    type: Literal["SEVASource"] = Field(default="SEVASource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")

    @field_validator("sequence_file_url")
    def pattern_sequence_file_url(cls, v):
        pattern = re.compile(
            r"^https?:\/\/(www\.)?[-a-zA-Z0-9@:%._\+~#=]{1,256}\.[a-zA-Z0-9()]{1,6}\b([-a-zA-Z0-9()@:%_\+.~#?&//=]*)$"
        )
        if isinstance(v, list):
            for element in v:
                if isinstance(element, str) and not pattern.match(element):
                    err_msg = f"Invalid sequence_file_url format: {element}"
                    raise ValueError(err_msg)
        elif isinstance(v, str) and not pattern.match(v):
            err_msg = f"Invalid sequence_file_url format: {v}"
            raise ValueError(err_msg)
        return v

    @field_validator("repository_id")
    def pattern_repository_id(cls, v):
        pattern = re.compile(r"^pSEVA\d+.*$")
        if isinstance(v, list):
            for element in v:
                if isinstance(element, str) and not pattern.match(element):
                    err_msg = f"Invalid repository_id format: {element}"
                    raise ValueError(err_msg)
        elif isinstance(v, str) and not pattern.match(v):
            err_msg = f"Invalid repository_id format: {v}"
            raise ValueError(err_msg)
        return v


class BenchlingUrlSource(RepositoryIdSource):
    """
    Represents the source of a sequence that is identified by a Benchling URL
    """

    repository_id: str = Field(default=..., description="""The url of the gb file associated with the sequence""")
    type: Literal["BenchlingUrlSource"] = Field(default="BenchlingUrlSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")

    @field_validator("repository_id")
    def pattern_repository_id(cls, v):
        pattern = re.compile(r"^https:\/\/benchling\.com\/.+\.gb$")
        if isinstance(v, list):
            for element in v:
                if isinstance(element, str) and not pattern.match(element):
                    err_msg = f"Invalid repository_id format: {element}"
                    raise ValueError(err_msg)
        elif isinstance(v, str) and not pattern.match(v):
            err_msg = f"Invalid repository_id format: {v}"
            raise ValueError(err_msg)
        return v


class SnapGenePlasmidSource(RepositoryIdSource):
    """
    Represents the source of a sequence from the SnapGene plasmid library identified by a SnapGene subpath of https://www.snapgene.com/plasmids/
    """

    repository_id: str = Field(
        default=...,
        description="""The subpath of the plasmid in the SnapGene plasmid library. Requesting the plasmid is possible with https://www.snapgene.com/local/fetch.php?set={category_path}&plasmid={plasmid['subpath']} where category_path is the left part of the subpath before the first / and plasmid is the subpath after the /.""",
    )
    type: Literal["SnapGenePlasmidSource"] = Field(
        default="SnapGenePlasmidSource", description="""Designates the class"""
    )
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")

    @field_validator("repository_id")
    def pattern_repository_id(cls, v):
        pattern = re.compile(r"^[^\/]+\/[^\/]+$")
        if isinstance(v, list):
            for element in v:
                if isinstance(element, str) and not pattern.match(element):
                    err_msg = f"Invalid repository_id format: {element}"
                    raise ValueError(err_msg)
        elif isinstance(v, str) and not pattern.match(v):
            err_msg = f"Invalid repository_id format: {v}"
            raise ValueError(err_msg)
        return v


class EuroscarfSource(RepositoryIdSource):
    """
    Represents the source of a sequence from the Euroscarf plasmid library
    """

    repository_id: str = Field(default=..., description="""The id of the plasmid in the Euroscarf plasmid library""")
    type: Literal["EuroscarfSource"] = Field(default="EuroscarfSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")

    @field_validator("repository_id")
    def pattern_repository_id(cls, v):
        pattern = re.compile(r"^P\d+$")
        if isinstance(v, list):
            for element in v:
                if isinstance(element, str) and not pattern.match(element):
                    err_msg = f"Invalid repository_id format: {element}"
                    raise ValueError(err_msg)
        elif isinstance(v, str) and not pattern.match(v):
            err_msg = f"Invalid repository_id format: {v}"
            raise ValueError(err_msg)
        return v


class IGEMSource(RepositoryIdSource):
    """
    Represents the source of a sequence from an iGEM collection
    """

    sequence_file_url: str = Field(
        default=..., description="""The URL of the sequence file, for now github repository"""
    )
    repository_id: str = Field(
        default=...,
        description="""The unique identifier of the sequence in the iGEM collection (for now, {part_id}-{plasmid_backbone}) pattern: ^[^-]+-[^-]+$""",
    )
    type: Literal["IGEMSource"] = Field(default="IGEMSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")

    @field_validator("sequence_file_url")
    def pattern_sequence_file_url(cls, v):
        pattern = re.compile(r"^.*.gb$")
        if isinstance(v, list):
            for element in v:
                if isinstance(element, str) and not pattern.match(element):
                    err_msg = f"Invalid sequence_file_url format: {element}"
                    raise ValueError(err_msg)
        elif isinstance(v, str) and not pattern.match(v):
            err_msg = f"Invalid sequence_file_url format: {v}"
            raise ValueError(err_msg)
        return v


class OpenDNACollectionsSource(RepositoryIdSource):
    """
    Represents the source of a sequence from the Open DNA collections
    """

    sequence_file_url: Optional[str] = Field(default=None, description="""The URL of a sequence file""")
    repository_id: str = Field(
        default=..., description="""Subpath of the sequence in the Open DNA collections repository"""
    )
    type: Literal["OpenDNACollectionsSource"] = Field(
        default="OpenDNACollectionsSource", description="""Designates the class"""
    )
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")

    @field_validator("sequence_file_url")
    def pattern_sequence_file_url(cls, v):
        pattern = re.compile(
            r"^https?:\/\/(www\.)?[-a-zA-Z0-9@:%._\+~#=]{1,256}\.[a-zA-Z0-9()]{1,6}\b([-a-zA-Z0-9()@:%_\+.~#?&//=]*)$"
        )
        if isinstance(v, list):
            for element in v:
                if isinstance(element, str) and not pattern.match(element):
                    err_msg = f"Invalid sequence_file_url format: {element}"
                    raise ValueError(err_msg)
        elif isinstance(v, str) and not pattern.match(v):
            err_msg = f"Invalid sequence_file_url format: {v}"
            raise ValueError(err_msg)
        return v

    @field_validator("repository_id")
    def pattern_repository_id(cls, v):
        pattern = re.compile(r"^[^\/]+\/[^\/]+$")
        if isinstance(v, list):
            for element in v:
                if isinstance(element, str) and not pattern.match(element):
                    err_msg = f"Invalid repository_id format: {element}"
                    raise ValueError(err_msg)
        elif isinstance(v, str) and not pattern.match(v):
            err_msg = f"Invalid repository_id format: {v}"
            raise ValueError(err_msg)
        return v


class NCBISequenceSource(RepositoryIdSource):
    """
    Represents the source of a sequence that is identified by an NCBI sequence accession
    """

    coordinates: Optional[str] = Field(
        default=None,
        description="""If provided, represents the location of a subsequence within the sequence identified by the sequence accession.""",
    )
    repository_id: str = Field(default=..., description="""The sequence accession (e.g. X60065.1)""")
    type: Literal["NCBISequenceSource"] = Field(default="NCBISequenceSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class GenomeCoordinatesSource(NCBISequenceSource):
    """
    Represents the source of a sequence that is identified by genome coordinates, requested from NCBI
    """

    assembly_accession: Optional[str] = Field(default=None, description="""The accession of the assembly""")
    locus_tag: Optional[str] = Field(default=None, description="""The locus tag of the sequence""")
    gene_id: Optional[int] = Field(default=None, description="""The gene id of the sequence""")
    coordinates: Optional[str] = Field(
        default=None,
        description="""If provided, represents the location of a subsequence within the sequence identified by the sequence accession.""",
    )
    repository_id: str = Field(default=..., description="""The sequence accession (e.g. X60065.1)""")
    type: Literal["GenomeCoordinatesSource"] = Field(
        default="GenomeCoordinatesSource", description="""Designates the class"""
    )
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class SequenceCutSource(Source):
    """
    Represents the source of a sequence that is a subfragment of another sequence, generated by sequence cutting.
    """

    left_edge: Optional[SequenceCut] = Field(default=None)
    right_edge: Optional[SequenceCut] = Field(default=None)
    type: Literal["SequenceCutSource"] = Field(default="SequenceCutSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class RestrictionEnzymeDigestionSource(SequenceCutSource):
    """
    Represents the source of a sequence that is a subfragment of another sequence, generated by sequence cutting using restriction enzymes.
    """

    left_edge: Optional[RestrictionSequenceCut] = Field(default=None)
    right_edge: Optional[RestrictionSequenceCut] = Field(default=None)
    type: Literal["RestrictionEnzymeDigestionSource"] = Field(
        default="RestrictionEnzymeDigestionSource", description="""Designates the class"""
    )
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class AssemblyFragment(SourceInput):
    """
    Represents a fragment in an assembly
    """

    left_location: Optional[str] = Field(default=None)
    right_location: Optional[str] = Field(default=None)
    reverse_complemented: bool = Field(
        default=..., description="""Whether the sequence is reverse complemented in the assembly"""
    )
    type: Literal["AssemblyFragment"] = Field(default="AssemblyFragment", description="""Designates the class""")
    sequence: int = Field(default=..., description="""The input sequence""")


class AssemblySource(Source):
    """
    Represents the source of a sequence that is an assembly of other sequences
    """

    circular: Optional[bool] = Field(default=None, description="""Whether the assembly is circular or not""")
    type: Literal["AssemblySource"] = Field(default="AssemblySource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class PCRSource(AssemblySource):
    """
    Represents the source of a sequence that is generated by PCR
    """

    add_primer_features: Optional[bool] = Field(
        default=False, description="""Whether to add primer features to the PCR product"""
    )
    circular: Optional[bool] = Field(default=None, description="""Whether the assembly is circular or not""")
    type: Literal["PCRSource"] = Field(default="PCRSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class LigationSource(AssemblySource):
    """
    Represents the source of a sequence that is generated by ligation with sticky or blunt ends.
    """

    circular: Optional[bool] = Field(default=None, description="""Whether the assembly is circular or not""")
    type: Literal["LigationSource"] = Field(default="LigationSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class HomologousRecombinationSource(AssemblySource):
    """
    Represents the source of a sequence that is generated by homologous recombination
    """

    circular: Optional[bool] = Field(default=None, description="""Whether the assembly is circular or not""")
    type: Literal["HomologousRecombinationSource"] = Field(
        default="HomologousRecombinationSource", description="""Designates the class"""
    )
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class GibsonAssemblySource(AssemblySource):
    """
    Represents the source of a sequence that is generated by Gibson assembly
    """

    circular: Optional[bool] = Field(default=None, description="""Whether the assembly is circular or not""")
    type: Literal["GibsonAssemblySource"] = Field(
        default="GibsonAssemblySource", description="""Designates the class"""
    )
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class InFusionSource(AssemblySource):
    """
    Represents the source of a sequence that is generated by In-Fusion cloning by Takara Bio
    """

    circular: Optional[bool] = Field(default=None, description="""Whether the assembly is circular or not""")
    type: Literal["InFusionSource"] = Field(default="InFusionSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class OverlapExtensionPCRLigationSource(AssemblySource):
    """
    Represents the source of a sequence that is generated by ligation of PCR products as part of overlap extension PCR. Algorithmically equivalent to Gibson assembly.
    """

    circular: Optional[bool] = Field(default=None, description="""Whether the assembly is circular or not""")
    type: Literal["OverlapExtensionPCRLigationSource"] = Field(
        default="OverlapExtensionPCRLigationSource", description="""Designates the class"""
    )
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class InVivoAssemblySource(AssemblySource):
    """
    Represents the source of a sequence that is generated by in vivo assembly. Algorithmically equivalent to Gibson assembly.
    """

    circular: Optional[bool] = Field(default=None, description="""Whether the assembly is circular or not""")
    type: Literal["InVivoAssemblySource"] = Field(
        default="InVivoAssemblySource", description="""Designates the class"""
    )
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class RestrictionAndLigationSource(AssemblySource):
    """
    Represents the source of a sequence that is generated by restriction and ligation
    """

    restriction_enzymes: list[str] = Field(default=...)
    circular: Optional[bool] = Field(default=None, description="""Whether the assembly is circular or not""")
    type: Literal["RestrictionAndLigationSource"] = Field(
        default="RestrictionAndLigationSource", description="""Designates the class"""
    )
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class GatewaySource(AssemblySource):
    """
    Represents the source of a sequence that is generated by Gateway cloning
    """

    reaction_type: GatewayReactionType = Field(default=...)
    greedy: Optional[bool] = Field(
        default=False,
        description="""Whether to use a greedy consensus sequence for att sites (see https://github.com/manulera/GateWayMine)""",
    )
    circular: Optional[bool] = Field(default=None, description="""Whether the assembly is circular or not""")
    type: Literal["GatewaySource"] = Field(default="GatewaySource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class CreLoxRecombinationSource(AssemblySource):
    """
    Represents the source of a sequence that is generated by Cre - Lox recombination
    """

    circular: Optional[bool] = Field(default=None, description="""Whether the assembly is circular or not""")
    type: Literal["CreLoxRecombinationSource"] = Field(
        default="CreLoxRecombinationSource", description="""Designates the class"""
    )
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class CRISPRSource(HomologousRecombinationSource):
    """
    Represents the source of a sequence that is generated by CRISPR
    """

    circular: Optional[bool] = Field(default=None, description="""Whether the assembly is circular or not""")
    type: Literal["CRISPRSource"] = Field(default="CRISPRSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class OligoHybridizationSource(Source):
    """
    Represents the source of a sequence that is generated by oligo hybridization
    """

    overhang_crick_3prime: Optional[int] = Field(
        default=None,
        description="""Taken from pydna's `dseq::ovhg`An integer describing the length of the crick strand overhang in the 5' of the molecule, or 3' of the crick strand""",
    )
    type: Literal["OligoHybridizationSource"] = Field(
        default="OligoHybridizationSource", description="""Designates the class"""
    )
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class PolymeraseExtensionSource(Source):
    """
    Represents the source of a sequence that is generated by polymerase extension
    """

    type: Literal["PolymeraseExtensionSource"] = Field(
        default="PolymeraseExtensionSource", description="""Designates the class"""
    )
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class Recombinase(ConfiguredBaseModel):
    name: Optional[str] = Field(default=None, description="""A human-readable name for a thing""")
    site1: str = Field(default=...)
    site2: str = Field(default=...)
    site1_name: Optional[str] = Field(default="site1")
    site2_name: Optional[str] = Field(default="site2")

    @field_validator("site1")
    def pattern_site1(cls, v):
        pattern = re.compile(r"^[A-Z]+[a-z]+[A-Z]+$")
        if isinstance(v, list):
            for element in v:
                if isinstance(element, str) and not pattern.match(element):
                    err_msg = f"Invalid site1 format: {element}"
                    raise ValueError(err_msg)
        elif isinstance(v, str) and not pattern.match(v):
            err_msg = f"Invalid site1 format: {v}"
            raise ValueError(err_msg)
        return v

    @field_validator("site2")
    def pattern_site2(cls, v):
        pattern = re.compile(r"^[A-Z]+[a-z]+[A-Z]+$")
        if isinstance(v, list):
            for element in v:
                if isinstance(element, str) and not pattern.match(element):
                    err_msg = f"Invalid site2 format: {element}"
                    raise ValueError(err_msg)
        elif isinstance(v, str) and not pattern.match(v):
            err_msg = f"Invalid site2 format: {v}"
            raise ValueError(err_msg)
        return v


class RecombinaseSource(AssemblySource):
    """
    Represents the source of a sequence that is generated by recombination using one or more recombinases
    """

    recombinases: list[Recombinase] = Field(default=...)
    circular: Optional[bool] = Field(default=None, description="""Whether the assembly is circular or not""")
    type: Literal["RecombinaseSource"] = Field(default="RecombinaseSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class CloningStrategy(ConfiguredBaseModel):
    """
    Represents a cloning strategy
    """

    sequences: list[Union[Sequence, TemplateSequence, TextFileSequence, ManuallyTypedSequence, Primer]] = Field(
        default=..., description="""The sequences that are used in the cloning strategy"""
    )
    sources: list[
        Union[
            Source,
            DatabaseSource,
            CollectionSource,
            ManuallyTypedSource,
            UploadedFileSource,
            RepositoryIdSource,
            SequenceCutSource,
            AssemblySource,
            OligoHybridizationSource,
            PolymeraseExtensionSource,
            AnnotationSource,
            ReverseComplementSource,
            PCRSource,
            LigationSource,
            HomologousRecombinationSource,
            GibsonAssemblySource,
            InFusionSource,
            OverlapExtensionPCRLigationSource,
            InVivoAssemblySource,
            RestrictionAndLigationSource,
            GatewaySource,
            CreLoxRecombinationSource,
            RecombinaseSource,
            CRISPRSource,
            RestrictionEnzymeDigestionSource,
            AddgeneIdSource,
            WekWikGeneIdSource,
            SEVASource,
            BenchlingUrlSource,
            SnapGenePlasmidSource,
            EuroscarfSource,
            IGEMSource,
            OpenDNACollectionsSource,
            NCBISequenceSource,
            GenomeCoordinatesSource,
        ]
    ] = Field(default=..., description="""The sources of the sequences that are used in the cloning strategy""")
    primers: Optional[list[Primer]] = Field(
        default=None, description="""The primers that are used in the cloning strategy"""
    )
    description: Optional[str] = Field(default=None, description="""A description of the cloning strategy""")
    files: Optional[list[Union[AssociatedFile, SequencingFile]]] = Field(
        default=None, description="""Files associated with this cloning strategy"""
    )
    schema_version: Optional[str] = Field(
        default=None, description="""The version of the schema that was used to generate this cloning strategy"""
    )
    backend_version: Optional[str] = Field(
        default=None, description="""The version of the backend that was used to generate this cloning strategy"""
    )
    frontend_version: Optional[str] = Field(
        default=None, description="""The version of the frontend that was used to generate this cloning strategy"""
    )


class AnnotationReport(ConfiguredBaseModel):
    """
    Represents a report of an annotation step
    """

    type: Literal["AnnotationReport"] = Field(default="AnnotationReport", description="""Designates the class""")


class PlannotateAnnotationReport(AnnotationReport):
    """
    Represents a report of an annotation step using Plannotate
    """

    sseqid: Optional[str] = Field(default=None)
    start_location: Optional[int] = Field(default=None)
    end_location: Optional[int] = Field(default=None)
    strand: Optional[int] = Field(default=None)
    percent_identity: Optional[float] = Field(default=None)
    full_length_of_feature_in_db: Optional[int] = Field(default=None)
    length_of_found_feature: Optional[int] = Field(default=None)
    percent_match_length: Optional[float] = Field(default=None)
    fragment: Optional[bool] = Field(default=None)
    database: Optional[str] = Field(default=None)
    Feature: Optional[str] = Field(default=None)
    Type: Optional[str] = Field(default=None)
    Description: Optional[str] = Field(default=None)
    sequence: Optional[str] = Field(default=None)
    type: Literal["PlannotateAnnotationReport"] = Field(
        default="PlannotateAnnotationReport", description="""Designates the class"""
    )


class AnnotationSource(Source):
    """
    Represents a computational step in which sequence features are annotated in a sequence
    """

    annotation_tool: AnnotationTool = Field(default=...)
    annotation_tool_version: Optional[str] = Field(default=None, description="""The version of the annotation tool""")
    annotation_report: Optional[list[Union[AnnotationReport, PlannotateAnnotationReport]]] = Field(default=None)
    type: Literal["AnnotationSource"] = Field(default="AnnotationSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class ReverseComplementSource(Source):
    """
    Represents the in-silico transformation of a sequence into its reverse complement
    """

    type: Literal["ReverseComplementSource"] = Field(
        default="ReverseComplementSource", description="""Designates the class"""
    )
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    input: Optional[list[Union[SourceInput, AssemblyFragment]]] = Field(
        default_factory=list,
        description="""The inputs to this source. If the source represents external import of a sequence, it's empty.""",
    )
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class AssociatedFile(ConfiguredBaseModel):
    """
    Represents a file associated with a sequence
    """

    type: Literal["AssociatedFile"] = Field(default="AssociatedFile", description="""Designates the class""")
    sequence_id: int = Field(default=..., description="""The sequence this file is associated with""")
    file_name: str = Field(default=..., description="""The name of the file""")
    file_type: AssociatedFileType = Field(default=..., description="""The type of file""")


class SequencingFile(AssociatedFile):
    """
    Represents a sequencing file and its alignment to a sequence
    """

    alignment: list[str] = Field(
        default=...,
        description="""The alignment of the sequencing read to the sequence. List of strings representing aligned sequences.""",
    )
    type: Literal["SequencingFile"] = Field(default="SequencingFile", description="""Designates the class""")
    sequence_id: int = Field(default=..., description="""The sequence this file is associated with""")
    file_name: str = Field(default=..., description="""The name of the file""")
    file_type: AssociatedFileType = Field(default=..., description="""The type of file""")


# Model rebuild
# see https://pydantic-docs.helpmanual.io/usage/models/#rebuilding-a-model
NamedThing.model_rebuild()
Sequence.model_rebuild()
TemplateSequence.model_rebuild()
TextFileSequence.model_rebuild()
ManuallyTypedSequence.model_rebuild()
Primer.model_rebuild()
SourceInput.model_rebuild()
SequenceCut.model_rebuild()
RestrictionSequenceCut.model_rebuild()
Source.model_rebuild()
DatabaseSource.model_rebuild()
CollectionSource.model_rebuild()
CollectionOption.model_rebuild()
CollectionOptionInfo.model_rebuild()
ManuallyTypedSource.model_rebuild()
UploadedFileSource.model_rebuild()
RepositoryIdSource.model_rebuild()
AddgeneIdSource.model_rebuild()
WekWikGeneIdSource.model_rebuild()
SEVASource.model_rebuild()
BenchlingUrlSource.model_rebuild()
SnapGenePlasmidSource.model_rebuild()
EuroscarfSource.model_rebuild()
IGEMSource.model_rebuild()
OpenDNACollectionsSource.model_rebuild()
NCBISequenceSource.model_rebuild()
GenomeCoordinatesSource.model_rebuild()
SequenceCutSource.model_rebuild()
RestrictionEnzymeDigestionSource.model_rebuild()
AssemblyFragment.model_rebuild()
AssemblySource.model_rebuild()
PCRSource.model_rebuild()
LigationSource.model_rebuild()
HomologousRecombinationSource.model_rebuild()
GibsonAssemblySource.model_rebuild()
InFusionSource.model_rebuild()
OverlapExtensionPCRLigationSource.model_rebuild()
InVivoAssemblySource.model_rebuild()
RestrictionAndLigationSource.model_rebuild()
GatewaySource.model_rebuild()
CreLoxRecombinationSource.model_rebuild()
CRISPRSource.model_rebuild()
OligoHybridizationSource.model_rebuild()
PolymeraseExtensionSource.model_rebuild()
Recombinase.model_rebuild()
RecombinaseSource.model_rebuild()
CloningStrategy.model_rebuild()
AnnotationReport.model_rebuild()
PlannotateAnnotationReport.model_rebuild()
AnnotationSource.model_rebuild()
ReverseComplementSource.model_rebuild()
AssociatedFile.model_rebuild()
SequencingFile.model_rebuild()
