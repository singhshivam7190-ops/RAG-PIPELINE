from dataclasses import dataclass, field

@dataclass
class ExtractedRights:
    source_document: str
    filename: str
    parties: list[str]            # Who is signing this contract
    licensor: str                 # Who is giving the rights
    licensee: str                 # Who is buying/receiving the rights
    content_covered: str          # What content is being licensed
    content_ids: list[str]        # Specific show names, song titles, IDs
    usage_rights: list[str]       # Streaming, broadcast, theatrical, etc.
    restrictions: list[str]       # Things they are explicitly NOT allowed to do
    territory: str                # Geographic region (e.g., India, Global)
    term_start: str               # Start date of contract
    term_end: str                 # Expiry date
    renewal_conditions: str       # Notice period, auto-renewal clause
    exclusivity: str              # Is this exclusive or non-exclusive
    royalty_or_fee: str           # Financial details if any
    governing_law: str            # Legal state/country rules
    raw_clauses: dict             # Literal text of key paragraphs (vital for citations!)
    confidence_score: float       # How complete is the extraction?
    extraction_warnings: list[str]# List of fields the AI could not locate
    contract_chunks: list[str] = field(default_factory=list) # The original raw chunks of the contract
