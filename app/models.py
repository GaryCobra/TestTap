from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Project:
    id: int = 0
    name: str = ""
    description: str | None = None
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    sort_order: int = 0


@dataclass
class ResourceType:
    id: int = 0
    name: str = ""
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class Entry:
    id: int = 0
    entry_key: str = ""
    value: str = ""
    resource_type_id: int = 0
    notes: str | None = None
    environment: str = "测试"
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class EntryProject:
    entry_id: int = 0
    project_id: int = 0
    sort_order: int = 0
