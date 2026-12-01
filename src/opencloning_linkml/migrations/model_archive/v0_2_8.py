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


class RepositoryName(str, Enum):
    addgene = "addgene"
    """
    Addgene
    """
    genbank = "genbank"
    """
    GenBank
    """
    benchling = "benchling"
    """
    Benchling
    """
    snapgene = "snapgene"
    """
    SnapGene plasmid library
    """
    euroscarf = "euroscarf"
    """
    Euroscarf (plasmids only)
    """
    igem = "igem"
    """
    iGEM collection
    """
    wekwikgene = "wekwikgene"
    """
    WekWikGene
    """
    seva = "seva"
    """
    SEVA (Standard European Vector Architecture)
    """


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

    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["Source"] = Field(default="Source", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class DatabaseSource(Source):
    """
    Represents the source of a sequence that is identified by a database id
    """

    database_id: int = Field(default=..., description="""The id of an entity in a database""")
    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["DatabaseSource"] = Field(default="DatabaseSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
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
    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["CollectionSource"] = Field(default="CollectionSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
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
        GenomeCoordinatesSource,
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
        CRISPRSource,
        RestrictionEnzymeDigestionSource,
        AddgeneIdSource,
        WekWikGeneIdSource,
        SEVASource,
        BenchlingUrlSource,
        SnapGenePlasmidSource,
        EuroscarfSource,
        IGEMSource,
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

    overhang_crick_3prime: Optional[int] = Field(
        default=0,
        description="""Taken from pydna's `dseq::ovhg`An integer describing the length of the crick strand overhang in the 5' of the molecule, or 3' of the crick strand""",
    )
    overhang_watson_3prime: Optional[int] = Field(
        default=0, description="""The equivalent of `overhang_crick_3prime` but for the watson strand"""
    )
    user_input: str = Field(default=...)
    circular: Optional[bool] = Field(default=None, description="""Whether the sequence is circular or not""")
    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["ManuallyTypedSource"] = Field(default="ManuallyTypedSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    id: int = Field(default=..., description="""A unique identifier for a thing""")

    @field_validator("user_input")
    def pattern_user_input(cls, v):
        pattern = re.compile(r"^[acgtACGT]+$")
        if isinstance(v, list):
            for element in v:
                if isinstance(element, str) and not pattern.match(element):
                    err_msg = f"Invalid user_input format: {element}"
                    raise ValueError(err_msg)
        elif isinstance(v, str) and not pattern.match(v):
            err_msg = f"Invalid user_input format: {v}"
            raise ValueError(err_msg)
        return v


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
    coordinates: Optional[SimpleSequenceLocation] = Field(
        default=None,
        description="""If provided, coordinates within the sequence of the file to extract a subsequence""",
    )
    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["UploadedFileSource"] = Field(default="UploadedFileSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class RepositoryIdSource(Source):
    """
    Represents the source of a sequence that is identified by a repository id
    """

    repository_id: str = Field(default=..., description="""The id of the sequence in the repository""")
    repository_name: RepositoryName = Field(default=...)
    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["RepositoryIdSource"] = Field(default="RepositoryIdSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class AddgeneIdSource(RepositoryIdSource):
    """
    Represents the source of a sequence that is identified by an Addgene id
    """

    sequence_file_url: Optional[str] = Field(default=None, description="""The URL of a sequence file""")
    addgene_sequence_type: Optional[AddgeneSequenceType] = Field(default=None)
    repository_id: str = Field(default=..., description="""The id of the sequence in the repository""")
    repository_name: RepositoryName = Field(default=...)
    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["AddgeneIdSource"] = Field(default="AddgeneIdSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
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
    Represents the source of a sequence that is identified by a WekWikGene id
    """

    sequence_file_url: Optional[str] = Field(default=None, description="""The URL of a sequence file""")
    repository_id: str = Field(default=..., description="""The id of the gene in the WekWik gene database""")
    repository_name: RepositoryName = Field(default=...)
    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["WekWikGeneIdSource"] = Field(default="WekWikGeneIdSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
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

    sequence_file_url: str = Field(
        default=...,
        description="""The URL of the sequence file, which can refer to a a gb file hosted on the SEVA website or an entry in the NCBI.""",
    )
    repository_id: str = Field(default=..., description="""The SEVA plasmid name""")
    repository_name: RepositoryName = Field(default=...)
    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["SEVASource"] = Field(default="SEVASource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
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
    repository_name: RepositoryName = Field(default=...)
    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["BenchlingUrlSource"] = Field(default="BenchlingUrlSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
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
    repository_name: RepositoryName = Field(default=...)
    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["SnapGenePlasmidSource"] = Field(
        default="SnapGenePlasmidSource", description="""Designates the class"""
    )
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    id: int = Field(default=..., description="""A unique identifier for a thing""")

    @field_validator("repository_id")
    def pattern_repository_id(cls, v):
        pattern = re.compile(r"^.+\/.+$")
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
    repository_name: RepositoryName = Field(default=...)
    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["EuroscarfSource"] = Field(default="EuroscarfSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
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
        description="""The unique identifier of the sequence in the iGEM collection (for now, {part_id}-{plasmid_backbone})""",
    )
    repository_name: RepositoryName = Field(default=...)
    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["IGEMSource"] = Field(default="IGEMSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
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


class GenomeCoordinatesSource(Source):
    """
    Represents the source of a sequence that is identified by genome coordinates, requested from NCBI
    """

    assembly_accession: Optional[str] = Field(default=None, description="""The accession of the assembly""")
    sequence_accession: str = Field(default=..., description="""The accession of the sequence""")
    locus_tag: Optional[str] = Field(default=None, description="""The locus tag of the sequence""")
    gene_id: Optional[int] = Field(default=None, description="""The gene id of the sequence""")
    start: int = Field(
        default=..., description="""The starting coordinate (1-based) of the sequence in the sequence accession"""
    )
    end: int = Field(
        default=..., description="""The ending coordinate (1-based) of the sequence in the sequence accession"""
    )
    strand: int = Field(
        default=..., description="""The strand of the sequence in the sequence accession, should be 1 or -1"""
    )
    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["GenomeCoordinatesSource"] = Field(
        default="GenomeCoordinatesSource", description="""Designates the class"""
    )
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class SequenceCutSource(Source):
    """
    Represents the source of a sequence that is a subfragment of another sequence, generated by sequence cutting.
    """

    left_edge: Optional[SequenceCut] = Field(default=None)
    right_edge: Optional[SequenceCut] = Field(default=None)
    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["SequenceCutSource"] = Field(default="SequenceCutSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class RestrictionEnzymeDigestionSource(SequenceCutSource):
    """
    Represents the source of a sequence that is a subfragment of another sequence, generated by sequence cutting using restriction enzymes.
    """

    left_edge: Optional[RestrictionSequenceCut] = Field(default=None)
    right_edge: Optional[RestrictionSequenceCut] = Field(default=None)
    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["RestrictionEnzymeDigestionSource"] = Field(
        default="RestrictionEnzymeDigestionSource", description="""Designates the class"""
    )
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class SimpleSequenceLocation(ConfiguredBaseModel):
    """
    Represents a location within a sequence, for now support for ranges only
    """

    start: int = Field(default=..., description="""The starting coordinate (0-based) of the location""")
    end: int = Field(default=..., description="""The ending coordinate (0-based) of the location""")
    strand: Optional[int] = Field(
        default=None, description="""The strand of the location, should be 1 or -1 or null"""
    )


class AssemblyFragment(ConfiguredBaseModel):
    """
    Represents a fragment in an assembly
    """

    sequence: int = Field(default=...)
    left_location: Optional[SimpleSequenceLocation] = Field(default=None)
    right_location: Optional[SimpleSequenceLocation] = Field(default=None)
    reverse_complemented: bool = Field(
        default=..., description="""Whether the sequence is reverse complemented in the assembly"""
    )


class AssemblySource(Source):
    """
    Represents the source of a sequence that is an assembly of other sequences
    """

    circular: Optional[bool] = Field(default=None, description="""Whether the assembly is circular or not""")
    assembly: Optional[list[AssemblyFragment]] = Field(
        default=None, description="""A list of the fragments that are assembled, in order"""
    )
    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["AssemblySource"] = Field(default="AssemblySource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class PCRSource(AssemblySource):
    """
    Represents the source of a sequence that is generated by PCR
    """

    add_primer_features: Optional[bool] = Field(
        default=False, description="""Whether to add primer features to the PCR product"""
    )
    circular: Optional[bool] = Field(default=None, description="""Whether the assembly is circular or not""")
    assembly: Optional[list[AssemblyFragment]] = Field(
        default=None, description="""A list of the fragments that are assembled, in order"""
    )
    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["PCRSource"] = Field(default="PCRSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class LigationSource(AssemblySource):
    """
    Represents the source of a sequence that is generated by ligation with sticky or blunt ends.
    """

    circular: Optional[bool] = Field(default=None, description="""Whether the assembly is circular or not""")
    assembly: Optional[list[AssemblyFragment]] = Field(
        default=None, description="""A list of the fragments that are assembled, in order"""
    )
    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["LigationSource"] = Field(default="LigationSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class HomologousRecombinationSource(AssemblySource):
    """
    Represents the source of a sequence that is generated by homologous recombination
    """

    circular: Optional[bool] = Field(default=None, description="""Whether the assembly is circular or not""")
    assembly: Optional[list[AssemblyFragment]] = Field(
        default=None, description="""A list of the fragments that are assembled, in order"""
    )
    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["HomologousRecombinationSource"] = Field(
        default="HomologousRecombinationSource", description="""Designates the class"""
    )
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class GibsonAssemblySource(AssemblySource):
    """
    Represents the source of a sequence that is generated by Gibson assembly
    """

    circular: Optional[bool] = Field(default=None, description="""Whether the assembly is circular or not""")
    assembly: Optional[list[AssemblyFragment]] = Field(
        default=None, description="""A list of the fragments that are assembled, in order"""
    )
    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["GibsonAssemblySource"] = Field(
        default="GibsonAssemblySource", description="""Designates the class"""
    )
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class InFusionSource(AssemblySource):
    """
    Represents the source of a sequence that is generated by In-Fusion cloning by Takara Bio
    """

    circular: Optional[bool] = Field(default=None, description="""Whether the assembly is circular or not""")
    assembly: Optional[list[AssemblyFragment]] = Field(
        default=None, description="""A list of the fragments that are assembled, in order"""
    )
    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["InFusionSource"] = Field(default="InFusionSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class OverlapExtensionPCRLigationSource(AssemblySource):
    """
    Represents the source of a sequence that is generated by ligation of PCR products as part of overlap extension PCR. Algorithmically equivalent to Gibson assembly.
    """

    circular: Optional[bool] = Field(default=None, description="""Whether the assembly is circular or not""")
    assembly: Optional[list[AssemblyFragment]] = Field(
        default=None, description="""A list of the fragments that are assembled, in order"""
    )
    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["OverlapExtensionPCRLigationSource"] = Field(
        default="OverlapExtensionPCRLigationSource", description="""Designates the class"""
    )
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class InVivoAssemblySource(AssemblySource):
    """
    Represents the source of a sequence that is generated by in vivo assembly. Algorithmically equivalent to Gibson assembly.
    """

    circular: Optional[bool] = Field(default=None, description="""Whether the assembly is circular or not""")
    assembly: Optional[list[AssemblyFragment]] = Field(
        default=None, description="""A list of the fragments that are assembled, in order"""
    )
    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["InVivoAssemblySource"] = Field(
        default="InVivoAssemblySource", description="""Designates the class"""
    )
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class RestrictionAndLigationSource(AssemblySource):
    """
    Represents the source of a sequence that is generated by restriction and ligation
    """

    restriction_enzymes: list[str] = Field(default=...)
    circular: Optional[bool] = Field(default=None, description="""Whether the assembly is circular or not""")
    assembly: Optional[list[AssemblyFragment]] = Field(
        default=None, description="""A list of the fragments that are assembled, in order"""
    )
    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["RestrictionAndLigationSource"] = Field(
        default="RestrictionAndLigationSource", description="""Designates the class"""
    )
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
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
    assembly: Optional[list[AssemblyFragment]] = Field(
        default=None, description="""A list of the fragments that are assembled, in order"""
    )
    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["GatewaySource"] = Field(default="GatewaySource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class CreLoxRecombinationSource(AssemblySource):
    """
    Represents the source of a sequence that is generated by Cre - Lox recombination
    """

    circular: Optional[bool] = Field(default=None, description="""Whether the assembly is circular or not""")
    assembly: Optional[list[AssemblyFragment]] = Field(
        default=None, description="""A list of the fragments that are assembled, in order"""
    )
    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["CreLoxRecombinationSource"] = Field(
        default="CreLoxRecombinationSource", description="""Designates the class"""
    )
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class CRISPRSource(HomologousRecombinationSource):
    """
    Represents the source of a sequence that is generated by CRISPR
    """

    guides: list[int] = Field(default=..., description="""The guide RNAs used in the CRISPR""")
    circular: Optional[bool] = Field(default=None, description="""Whether the assembly is circular or not""")
    assembly: Optional[list[AssemblyFragment]] = Field(
        default=None, description="""A list of the fragments that are assembled, in order"""
    )
    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["CRISPRSource"] = Field(default="CRISPRSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class OligoHybridizationSource(Source):
    """
    Represents the source of a sequence that is generated by oligo hybridization
    """

    overhang_crick_3prime: Optional[int] = Field(
        default=None,
        description="""Taken from pydna's `dseq::ovhg`An integer describing the length of the crick strand overhang in the 5' of the molecule, or 3' of the crick strand""",
    )
    forward_oligo: int = Field(default=..., description="""The forward oligo used in the hybridization""")
    reverse_oligo: int = Field(default=..., description="""The reverse oligo used in the hybridization""")
    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["OligoHybridizationSource"] = Field(
        default="OligoHybridizationSource", description="""Designates the class"""
    )
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class PolymeraseExtensionSource(Source):
    """
    Represents the source of a sequence that is generated by polymerase extension
    """

    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["PolymeraseExtensionSource"] = Field(
        default="PolymeraseExtensionSource", description="""Designates the class"""
    )
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class CloningStrategy(ConfiguredBaseModel):
    """
    Represents a cloning strategy
    """

    sequences: list[Union[Sequence, TemplateSequence, TextFileSequence, Primer]] = Field(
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
            GenomeCoordinatesSource,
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
            CRISPRSource,
            RestrictionEnzymeDigestionSource,
            AddgeneIdSource,
            WekWikGeneIdSource,
            SEVASource,
            BenchlingUrlSource,
            SnapGenePlasmidSource,
            EuroscarfSource,
            IGEMSource,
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
    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["AnnotationSource"] = Field(default="AnnotationSource", description="""Designates the class""")
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
    id: int = Field(default=..., description="""A unique identifier for a thing""")


class ReverseComplementSource(Source):
    """
    Represents the in-silico transformation of a sequence into its reverse complement
    """

    input: Optional[list[int]] = Field(
        default=None,
        description="""The sequences that are an input to this source. If the source represents external import of a sequence, it's empty.""",
    )
    output: Optional[int] = Field(
        default=None, description="""Identifier of the sequence that is the output of this source."""
    )
    type: Literal["ReverseComplementSource"] = Field(
        default="ReverseComplementSource", description="""Designates the class"""
    )
    output_name: Optional[str] = Field(default=None, description="""Used to specify the name of the output sequence""")
    database_id: Optional[int] = Field(default=None, description="""The id of an entity in a database""")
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
Primer.model_rebuild()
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
GenomeCoordinatesSource.model_rebuild()
SequenceCutSource.model_rebuild()
RestrictionEnzymeDigestionSource.model_rebuild()
SimpleSequenceLocation.model_rebuild()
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
CloningStrategy.model_rebuild()
AnnotationReport.model_rebuild()
PlannotateAnnotationReport.model_rebuild()
AnnotationSource.model_rebuild()
ReverseComplementSource.model_rebuild()
AssociatedFile.model_rebuild()
SequencingFile.model_rebuild()
