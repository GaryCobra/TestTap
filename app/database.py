import sqlite3
from datetime import datetime
from app.models import Project, ResourceType, Entry
from typing import Optional

DEFAULT_ENVIRONMENT = "测试"


class DatabaseHelper:
    def __init__(self, db_path: str):
        self._db_path = db_path
        self._conn: Optional[sqlite3.Connection] = None

    def _connect(self) -> sqlite3.Connection:
        if self._db_path == ":memory:":
            if self._conn is None:
                self._conn = sqlite3.connect(self._db_path)
                self._conn.row_factory = sqlite3.Row
            return self._conn
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def close(self):
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def initialize(self):
        with self._connect() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS projects (
                    Id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    Name        TEXT NOT NULL UNIQUE,
                    Description TEXT,
                    CreatedAt   TEXT NOT NULL,
                    SortOrder   INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS resource_types (
                    Id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    Name        TEXT NOT NULL UNIQUE,
                    CreatedAt   TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS entries (
                    Id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    EntryKey        TEXT NOT NULL,
                    Value           TEXT NOT NULL,
                    ResourceTypeId  INTEGER NOT NULL REFERENCES resource_types(Id),
                    Notes           TEXT,
                    CreatedAt       TEXT NOT NULL,
                    UpdatedAt       TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS entry_projects (
                    EntryId     INTEGER NOT NULL REFERENCES entries(Id) ON DELETE CASCADE,
                    ProjectId   INTEGER NOT NULL REFERENCES projects(Id) ON DELETE CASCADE,
                    SortOrder   INTEGER NOT NULL DEFAULT 0,
                    PRIMARY KEY (EntryId, ProjectId)
                );
                CREATE TABLE IF NOT EXISTS settings (
                    Key     TEXT PRIMARY KEY,
                    Value   TEXT
                );
            """)
            for name in ("账号", "地址", "配置"):
                row = conn.execute(
                    "SELECT COUNT(*) FROM resource_types WHERE Name = ?", (name,)
                ).fetchone()
                if row[0] == 0:
                    conn.execute(
                        "INSERT INTO resource_types (Name, CreatedAt) VALUES (?, ?)",
                        (name, datetime.now().isoformat())
                    )
            cursor = conn.execute("PRAGMA table_info(entries)")
            cols = [row[1] for row in cursor.fetchall()]
            if "Environment" not in cols:
                conn.execute(f"ALTER TABLE entries ADD COLUMN Environment TEXT NOT NULL DEFAULT '{DEFAULT_ENVIRONMENT}'")

    # === Projects ===

    def get_all_projects(self) -> list[Project]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT Id, Name, Description, CreatedAt, SortOrder FROM projects ORDER BY SortOrder, Name"
            ).fetchall()
            return [Project(id=r[0], name=r[1], description=r[2], created_at=r[3], sort_order=r[4]) for r in rows]

    def get_project_by_id(self, pid: int) -> Optional[Project]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT Id, Name, Description, CreatedAt, SortOrder FROM projects WHERE Id = ?", (pid,)
            ).fetchone()
            if row is None:
                return None
            return Project(id=row[0], name=row[1], description=row[2], created_at=row[3], sort_order=row[4])

    def insert_project(self, project: Project) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO projects (Name, Description, CreatedAt, SortOrder) VALUES (?, ?, ?, ?)",
                (project.name, project.description, datetime.now().isoformat(), project.sort_order)
            )
            return cur.lastrowid

    def update_project(self, project: Project) -> bool:
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE projects SET Name = ?, Description = ?, SortOrder = ? WHERE Id = ?",
                (project.name, project.description, project.sort_order, project.id)
            )
            return cur.rowcount > 0

    def delete_project(self, pid: int) -> bool:
        with self._connect() as conn:
            conn.execute("DELETE FROM entry_projects WHERE ProjectId = ?", (pid,))
            cur = conn.execute("DELETE FROM projects WHERE Id = ?", (pid,))
            return cur.rowcount > 0

    # === Resource Types ===

    def get_all_resource_types(self) -> list[ResourceType]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT Id, Name, CreatedAt FROM resource_types ORDER BY Id"
            ).fetchall()
            return [ResourceType(id=r[0], name=r[1], created_at=r[2]) for r in rows]

    def insert_resource_type(self, name: str) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO resource_types (Name, CreatedAt) VALUES (?, ?)",
                (name, datetime.now().isoformat())
            )
            return cur.lastrowid

    def update_resource_type(self, rt: ResourceType) -> bool:
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE resource_types SET Name = ? WHERE Id = ?",
                (rt.name, rt.id)
            )
            return cur.rowcount > 0

    def delete_resource_type(self, rtid: int) -> bool:
        with self._connect() as conn:
            conn.execute("DELETE FROM entry_projects WHERE EntryId IN (SELECT Id FROM entries WHERE ResourceTypeId = ?)", (rtid,))
            conn.execute("DELETE FROM entries WHERE ResourceTypeId = ?", (rtid,))
            cur = conn.execute("DELETE FROM resource_types WHERE Id = ?", (rtid,))
            return cur.rowcount > 0

    # === Entries ===

    def get_entry_by_id(self, eid: int) -> Optional[Entry]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT Id, EntryKey, Value, ResourceTypeId, Notes, Environment, CreatedAt, UpdatedAt FROM entries WHERE Id = ?",
                (eid,)
            ).fetchone()
            if row is None:
                return None
            return Entry(id=row[0], entry_key=row[1], value=row[2], resource_type_id=row[3],
                         notes=row[4],                 environment=row[5] or DEFAULT_ENVIRONMENT, created_at=row[6], updated_at=row[7])

    def get_entries_by_project(self, pid: int, environment: Optional[str] = None) -> list[Entry]:
        with self._connect() as conn:
            sql = """
                SELECT e.Id, e.EntryKey, e.Value, e.ResourceTypeId, e.Notes, e.Environment, e.CreatedAt, e.UpdatedAt
                FROM entries e
                JOIN entry_projects ep ON e.Id = ep.EntryId
                WHERE ep.ProjectId = ?
            """
            params: list = [pid]
            if environment is not None:
                sql += " AND e.Environment = ?"
                params.append(environment)
            sql += " ORDER BY ep.SortOrder, e.EntryKey"
            rows = conn.execute(sql, params).fetchall()
            return [Entry(id=r[0], entry_key=r[1], value=r[2], resource_type_id=r[3],
                          notes=r[4], environment=r[5] or "测试", created_at=r[6], updated_at=r[7]) for r in rows]

    def search_entries(self, keyword: str, project_id: Optional[int] = None, environment: Optional[str] = None) -> list[Entry]:
        with self._connect() as conn:
            sql = """
                SELECT DISTINCT e.Id, e.EntryKey, e.Value, e.ResourceTypeId, e.Notes, e.Environment, e.CreatedAt, e.UpdatedAt
                FROM entries e
            """
            params: list = []
            if project_id is not None:
                sql += " JOIN entry_projects ep ON e.Id = ep.EntryId AND ep.ProjectId = ?"
                params.append(project_id)
            conditions = []
            kw = f"%{keyword}%"
            conditions.append("(e.EntryKey LIKE ? OR e.Notes LIKE ?)")
            params.extend([kw, kw])
            if environment is not None:
                conditions.append("e.Environment = ?")
                params.append(environment)
            sql += " WHERE " + " AND ".join(conditions) + " ORDER BY e.EntryKey"
            rows = conn.execute(sql, params).fetchall()
            return [Entry(id=r[0], entry_key=r[1], value=r[2], resource_type_id=r[3],
                          notes=r[4], environment=r[5] or "测试", created_at=r[6], updated_at=r[7]) for r in rows]

    def search_entries_quick(self, keyword: str) -> list[tuple[Entry, str]]:
        with self._connect() as conn:
            kw = f"%{keyword}%"
            rows = conn.execute("""
                SELECT e.Id, e.EntryKey, e.Value, e.ResourceTypeId, e.Notes, e.Environment, e.CreatedAt, e.UpdatedAt,
                       rt.Name as TypeName
                FROM entries e
                JOIN resource_types rt ON e.ResourceTypeId = rt.Id
                WHERE e.EntryKey LIKE ?
                ORDER BY e.EntryKey
                LIMIT 8
            """, (kw,)).fetchall()
            result = []
            for r in rows:
                entry = Entry(id=r[0], entry_key=r[1], value=r[2], resource_type_id=r[3],
                               notes=r[4], environment=r[5] or DEFAULT_ENVIRONMENT, created_at=r[6], updated_at=r[7])
                result.append((entry, r[8]))
            return result

    def insert_entry(self, entry: Entry) -> int:
        with self._connect() as conn:
            now = datetime.now().isoformat()
            cur = conn.execute(
                "INSERT INTO entries (EntryKey, Value, ResourceTypeId, Notes, Environment, CreatedAt, UpdatedAt) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (entry.entry_key, entry.value, entry.resource_type_id, entry.notes, entry.environment, now, now)
            )
            return cur.lastrowid

    def update_entry(self, entry: Entry) -> bool:
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE entries SET EntryKey = ?, Value = ?, ResourceTypeId = ?, Notes = ?, Environment = ?, UpdatedAt = ? WHERE Id = ?",
                (entry.entry_key, entry.value, entry.resource_type_id, entry.notes, entry.environment, datetime.now().isoformat(), entry.id)
            )
            return cur.rowcount > 0

    def delete_entry(self, eid: int) -> bool:
        with self._connect() as conn:
            conn.execute("DELETE FROM entry_projects WHERE EntryId = ?", (eid,))
            cur = conn.execute("DELETE FROM entries WHERE Id = ?", (eid,))
            return cur.rowcount > 0

    # === Entry-Project Association ===

    def get_project_ids_for_entry(self, eid: int) -> list[int]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT ProjectId FROM entry_projects WHERE EntryId = ? ORDER BY SortOrder", (eid,)
            ).fetchall()
            return [r[0] for r in rows]

    def set_entry_projects(self, eid: int, project_ids: list[int]):
        with self._connect() as conn:
            conn.execute("DELETE FROM entry_projects WHERE EntryId = ?", (eid,))
            for i, pid in enumerate(project_ids):
                conn.execute(
                    "INSERT INTO entry_projects (EntryId, ProjectId, SortOrder) VALUES (?, ?, ?)",
                    (eid, pid, i)
                )

    # === Settings ===

    def get_setting(self, key: str) -> Optional[str]:
        with self._connect() as conn:
            row = conn.execute("SELECT Value FROM settings WHERE Key = ?", (key,)).fetchone()
            return row[0] if row else None

    def set_setting(self, key: str, value: str):
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO settings (Key, Value) VALUES (?, ?) ON CONFLICT(Key) DO UPDATE SET Value = ?",
                (key, value, value)
            )
