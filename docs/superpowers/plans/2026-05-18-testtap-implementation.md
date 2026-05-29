# TestTap Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a lightweight Windows desktop app for managing test environment credentials organized by project, with encrypted storage, global hotkey, and system tray.

**Architecture:** .NET 8 WinForms app with NativeAOT publishing. SQLite for structured storage with 4 tables (projects, resource_types, entries, entry_projects). Two-layer encryption: DPAPI for all stored values, PBKDF2 for app master password. Single exe with no runtime dependencies.

**Tech Stack:** .NET 8 WinForms, NativeAOT, SQLite (Microsoft.Data.Sqlite), Windows DPAPI, PBKDF2, xUnit for unit tests.

---

## File Structure

```
TestTap/
├── TestTap.sln
├── TestTap/
│   ├── TestTap.csproj
│   ├── Program.cs
│   ├── GlobalUsings.cs
│   ├── Forms/
│   │   ├── AuthForm.cs
│   │   ├── AuthForm.Designer.cs
│   │   ├── SetupForm.cs
│   │   ├── SetupForm.Designer.cs
│   │   ├── MainForm.cs
│   │   ├── MainForm.Designer.cs
│   │   ├── EntryForm.cs
│   │   ├── EntryForm.Designer.cs
│   │   ├── ManageTypesForm.cs
│   │   ├── ManageTypesForm.Designer.cs
│   │   ├── ChangePasswordForm.cs
│   │   └── ChangePasswordForm.Designer.cs
│   ├── Data/
│   │   ├── DatabaseHelper.cs
│   │   └── Models.cs
│   ├── Security/
│   │   ├── PasswordHasher.cs
│   │   └── DpapiEncryption.cs
│   ├── Helpers/
│   │   ├── HotkeyManager.cs
│   │   ├── ConfigManager.cs
│   │   └── AutoLockManager.cs
│   └── Resources/
│       └── tray_icon.ico
└── TestTap.Tests/
    ├── TestTap.Tests.csproj
    ├── PasswordHasherTests.cs
    ├── DpapiEncryptionTests.cs
    ├── DatabaseHelperTests.cs
    └── ConfigManagerTests.cs
```

---

### Task 1: Solution & Project Scaffolding

**Files:**
- Create: `TestTap/TestTap.sln`
- Create: `TestTap/TestTap/TestTap.csproj`
- Create: `TestTap/TestTap/GlobalUsings.cs`
- Create: `TestTap/TestTap.Tests/TestTap.Tests.csproj`

- [ ] **Step 1: Create solution directory structure**

```bash
mkdir -p TestTap/TestTap/Forms
mkdir -p TestTap/TestTap/Data
mkdir -p TestTap/TestTap/Security
mkdir -p TestTap/TestTap/Helpers
mkdir -p TestTap/TestTap/Resources
mkdir -p TestTap/TestTap.Tests
```

- [ ] **Step 2: Create main project .csproj**

File `TestTap/TestTap/TestTap.csproj`:
```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>WinExe</OutputType>
    <TargetFramework>net8.0-windows</TargetFramework>
    <Nullable>enable</Nullable>
    <UseWindowsForms>true</UseWindowsForms>
    <ImplicitUsings>enable</ImplicitUsings>
    <PublishAot>true</PublishAot>
    <SelfContained>true</SelfContained>
    <RootNamespace>TestTap</RootNamespace>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="Microsoft.Data.Sqlite" Version="8.0.0" />
    <PackageReference Include="System.Security.Cryptography.ProtectedData" Version="8.0.0" />
  </ItemGroup>
</Project>
```

- [ ] **Step 3: Create test project .csproj**

File `TestTap/TestTap.Tests/TestTap.Tests.csproj`:
```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net8.0-windows</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
    <UseWindowsForms>true</UseWindowsForms>
    <IsPackable>false</IsPackable>
    <IsTestProject>true</IsTestProject>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="Microsoft.NET.Test.Sdk" Version="17.9.0" />
    <PackageReference Include="xunit" Version="2.7.0" />
    <PackageReference Include="xunit.runner.visualstudio" Version="2.5.7" />
    <PackageReference Include="Microsoft.Data.Sqlite" Version="8.0.0" />
    <PackageReference Include="System.Security.Cryptography.ProtectedData" Version="8.0.0" />
  </ItemGroup>
  <ItemGroup>
    <ProjectReference Include="..\TestTap\TestTap.csproj" />
  </ItemGroup>
</Project>
```

- [ ] **Step 4: Create GlobalUsings.cs**

File `TestTap/TestTap/GlobalUsings.cs`:
```csharp
global using System.Text;
global using System.Security.Cryptography;
global using Microsoft.Data.Sqlite;
global using TestTap.Data;
global using TestTap.Security;
global using TestTap.Helpers;
```

- [ ] **Step 5: Create solution file and verify build**

```bash
cd TestTap
dotnet new sln --name TestTap
dotnet sln add TestTap/TestTap.csproj
dotnet sln add TestTap.Tests/TestTap.Tests.csproj
dotnet build
```

Expected: Build succeeds with no errors.

- [ ] **Step 6: Commit**

```bash
git add TestTap/
git commit -m "chore: scaffold TestTap solution with .NET 8 WinForms + NativeAOT"
```

---

### Task 2: Models (Entity Classes)

**Files:**
- Create: `TestTap/TestTap/Data/Models.cs`
- Create: `TestTap/TestTap.Tests/ModelsTests.cs`

- [ ] **Step 1: Write the failing test for model properties**

File `TestTap/TestTap.Tests/ModelsTests.cs`:
```csharp
using Xunit;
using TestTap.Data;

namespace TestTap.Tests;

public class ModelsTests
{
    [Fact]
    public void Project_Has_Required_Properties()
    {
        var p = new Project { Name = "商城A项目" };
        Assert.Equal("商城A项目", p.Name);
        Assert.Equal(0, p.SortOrder);
        Assert.False(string.IsNullOrEmpty(p.CreatedAt));
    }

    [Fact]
    public void ResourceType_Has_Required_Properties()
    {
        var rt = new ResourceType { Name = "账号" };
        Assert.Equal("账号", rt.Name);
        Assert.False(string.IsNullOrEmpty(rt.CreatedAt));
    }

    [Fact]
    public void Entry_Has_Required_Properties()
    {
        var e = new Entry { EntryKey = "test01", Value = "encrypted", ResourceTypeId = 1 };
        Assert.Equal("test01", e.EntryKey);
        Assert.False(string.IsNullOrEmpty(e.CreatedAt));
        Assert.False(string.IsNullOrEmpty(e.UpdatedAt));
    }

    [Fact]
    public void EntryProject_Has_Properties()
    {
        var ep = new EntryProject { EntryId = 1, ProjectId = 2, SortOrder = 0 };
        Assert.Equal(1, ep.EntryId);
        Assert.Equal(2, ep.ProjectId);
    }
}
```

- [ ] **Step 2: Run test to verify it fails**

```bash
dotnet test TestTap.Tests/TestTap.Tests.csproj
```
Expected: Build error - `Project`, `ResourceType`, `Entry`, `EntryProject` not found.

- [ ] **Step 3: Implement Models.cs**

File `TestTap/TestTap/Data/Models.cs`:
```csharp
namespace TestTap.Data;

public class Project
{
    public int Id { get; set; }
    public string Name { get; set; } = "";
    public string? Description { get; set; }
    public string CreatedAt { get; set; } = DateTime.Now.ToString("O");
    public int SortOrder { get; set; }
}

public class ResourceType
{
    public int Id { get; set; }
    public string Name { get; set; } = "";
    public string CreatedAt { get; set; } = DateTime.Now.ToString("O");
}

public class Entry
{
    public int Id { get; set; }
    public string EntryKey { get; set; } = "";
    public string Value { get; set; } = "";
    public int ResourceTypeId { get; set; }
    public string? Notes { get; set; }
    public string CreatedAt { get; set; } = DateTime.Now.ToString("O");
    public string UpdatedAt { get; set; } = DateTime.Now.ToString("O");
}

public class EntryProject
{
    public int EntryId { get; set; }
    public int ProjectId { get; set; }
    public int SortOrder { get; set; }
}
```

- [ ] **Step 4: Run test to verify it passes**

```bash
dotnet test TestTap.Tests/TestTap.Tests.csproj
```
Expected: All 4 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add TestTap/TestTap/Data/Models.cs TestTap/TestTap.Tests/ModelsTests.cs
git commit -m "feat: add entity models for projects, resource types, entries"
```

---

### Task 3: PasswordHasher (PBKDF2)

**Files:**
- Create: `TestTap/TestTap/Security/PasswordHasher.cs`
- Create: `TestTap/TestTap.Tests/PasswordHasherTests.cs`

- [ ] **Step 1: Write the failing test**

File `TestTap/TestTap.Tests/PasswordHasherTests.cs`:
```csharp
using Xunit;
using TestTap.Security;

namespace TestTap.Tests;

public class PasswordHasherTests
{
    [Fact]
    public void CreateHash_Returns_HashAndSalt()
    {
        var (hash, salt) = PasswordHasher.CreateHash("Test123!");
        Assert.False(string.IsNullOrEmpty(hash));
        Assert.False(string.IsNullOrEmpty(salt));
        Assert.NotEqual(hash, salt);
    }

    [Fact]
    public void VerifyPassword_Returns_True_ForCorrectPassword()
    {
        var (hash, salt) = PasswordHasher.CreateHash("Test123!");
        Assert.True(PasswordHasher.VerifyPassword("Test123!", hash, salt));
    }

    [Fact]
    public void VerifyPassword_Returns_False_ForWrongPassword()
    {
        var (hash, salt) = PasswordHasher.CreateHash("Test123!");
        Assert.False(PasswordHasher.VerifyPassword("WrongPassword", hash, salt));
    }

    [Fact]
    public void SamePassword_Produces_DifferentHashes()
    {
        var (hash1, _) = PasswordHasher.CreateHash("Test123!");
        var (hash2, _) = PasswordHasher.CreateHash("Test123!");
        Assert.NotEqual(hash1, hash2);
    }
}
```

- [ ] **Step 2: Run test to verify it fails**

```bash
dotnet test TestTap.Tests/TestTap.Tests.csproj
```
Expected: Build error - `PasswordHasher` not found.

- [ ] **Step 3: Implement PasswordHasher**

File `TestTap/TestTap/Security/PasswordHasher.cs`:
```csharp
namespace TestTap.Security;

public static class PasswordHasher
{
    private const int Iterations = 100000;
    private const int HashSize = 32;
    private const int SaltSize = 16;

    public static (string hash, string salt) CreateHash(string password)
    {
        byte[] salt = RandomNumberGenerator.GetBytes(SaltSize);
        byte[] hash = Rfc2898DeriveBytes.Pbkdf2(
            password, salt, Iterations, HashAlgorithmName.SHA256, HashSize);
        return (Convert.ToBase64String(hash), Convert.ToBase64String(salt));
    }

    public static bool VerifyPassword(string password, string storedHash, string storedSalt)
    {
        byte[] salt = Convert.FromBase64String(storedSalt);
        byte[] hash = Rfc2898DeriveBytes.Pbkdf2(
            password, salt, Iterations, HashAlgorithmName.SHA256, HashSize);
        return Convert.ToBase64String(hash) == storedHash;
    }
}
```

- [ ] **Step 4: Run test to verify it passes**

```bash
dotnet test TestTap.Tests/TestTap.Tests.csproj
```
Expected: All 4 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add TestTap/TestTap/Security/PasswordHasher.cs TestTap/TestTap.Tests/PasswordHasherTests.cs
git commit -m "feat: add PBKDF2 password hashing"
```

---

### Task 4: DpapiEncryption

**Files:**
- Create: `TestTap/TestTap/Security/DpapiEncryption.cs`
- Create: `TestTap/TestTap.Tests/DpapiEncryptionTests.cs`

- [ ] **Step 1: Write the failing test**

File `TestTap/TestTap.Tests/DpapiEncryptionTests.cs`:
```csharp
using Xunit;
using TestTap.Security;

namespace TestTap.Tests;

public class DpapiEncryptionTests
{
    [Fact]
    public void Encrypt_Then_Decrypt_Returns_Original()
    {
        string original = "myPassword123!@#";
        string encrypted = DpapiEncryption.Encrypt(original);
        Assert.NotEqual(original, encrypted);
        string decrypted = DpapiEncryption.Decrypt(encrypted);
        Assert.Equal(original, decrypted);
    }

    [Fact]
    public void Encrypt_Produces_Base64()
    {
        string encrypted = DpapiEncryption.Encrypt("test");
        // Should be valid base64
        var _ = Convert.FromBase64String(encrypted);
    }

    [Fact]
    public void SameInput_Produces_DifferentOutput()
    {
        string e1 = DpapiEncryption.Encrypt("hello");
        string e2 = DpapiEncryption.Encrypt("hello");
        Assert.NotEqual(e1, e2); // DPAPI includes random salt
    }
}
```

- [ ] **Step 2: Run test to verify it fails**

```bash
dotnet test TestTap.Tests/TestTap.Tests.csproj
```
Expected: Build error - `DpapiEncryption` not found.

- [ ] **Step 3: Implement DpapiEncryption**

File `TestTap/TestTap/Security/DpapiEncryption.cs`:
```csharp
using System.Security.Cryptography;

namespace TestTap.Security;

public static class DpapiEncryption
{
    public static string Encrypt(string plainText)
    {
        byte[] plainBytes = Encoding.UTF8.GetBytes(plainText);
        byte[] encrypted = ProtectedData.Protect(
            plainBytes, null, DataProtectionScope.CurrentUser);
        return Convert.ToBase64String(encrypted);
    }

    public static string Decrypt(string encryptedBase64)
    {
        byte[] encrypted = Convert.FromBase64String(encryptedBase64);
        byte[] plainBytes = ProtectedData.Unprotect(
            encrypted, null, DataProtectionScope.CurrentUser);
        return Encoding.UTF8.GetString(plainBytes);
    }
}
```

- [ ] **Step 4: Run test to verify it passes**

```bash
dotnet test TestTap.Tests/TestTap.Tests.csproj
```
Expected: All 3 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add TestTap/TestTap/Security/DpapiEncryption.cs TestTap/TestTap.Tests/DpapiEncryptionTests.cs
git commit -m "feat: add DPAPI encryption for stored values"
```

---

### Task 5: DatabaseHelper (SQLite CRUD)

**Files:**
- Create: `TestTap/TestTap/Data/DatabaseHelper.cs`
- Create: `TestTap/TestTap.Tests/DatabaseHelperTests.cs`

- [ ] **Step 1: Write the failing test**

File `TestTap/TestTap.Tests/DatabaseHelperTests.cs`:
```csharp
using Xunit;
using TestTap.Data;

namespace TestTap.Tests;

public class DatabaseHelperTests : IDisposable
{
    private readonly string _testDb;

    public DatabaseHelperTests()
    {
        _testDb = Path.GetTempFileName() + ".db";
        DatabaseHelper.Initialize(_testDb);
    }

    public void Dispose()
    {
        if (File.Exists(_testDb))
            File.Delete(_testDb);
    }

    [Fact]
    public void Initialize_Creates_Tables()
    {
        // Verify projects table exists via insert
        int id = DatabaseHelper.InsertProject(new Project { Name = "Test" });
        Assert.True(id > 0);
    }

    [Fact]
    public void InsertProject_And_GetAllProjects()
    {
        DatabaseHelper.InsertProject(new Project { Name = "项目A", Description = "desc", SortOrder = 1 });
        DatabaseHelper.InsertProject(new Project { Name = "项目B" });
        var projects = DatabaseHelper.GetAllProjects();
        Assert.Equal(2, projects.Count);
    }

    [Fact]
    public void UpdateProject_Modifies_Name()
    {
        int id = DatabaseHelper.InsertProject(new Project { Name = "Old" });
        DatabaseHelper.UpdateProject(new Project { Id = id, Name = "New" });
        var p = DatabaseHelper.GetProjectById(id);
        Assert.Equal("New", p?.Name);
    }

    [Fact]
    public void DeleteProject_Removes_Project()
    {
        int id = DatabaseHelper.InsertProject(new Project { Name = "ToDelete" });
        DatabaseHelper.DeleteProject(id);
        Assert.Null(DatabaseHelper.GetProjectById(id));
    }

    [Fact]
    public void ResourceType_CRUD()
    {
        int id = DatabaseHelper.InsertResourceType("账号");
        var types = DatabaseHelper.GetAllResourceTypes();
        Assert.Contains(types, t => t.Name == "账号");
        DatabaseHelper.DeleteResourceType(id);
        types = DatabaseHelper.GetAllResourceTypes();
        Assert.DoesNotContain(types, t => t.Name == "账号");
    }

    [Fact]
    public void Entry_CRUD_With_ProjectAssociation()
    {
        int projId = DatabaseHelper.InsertProject(new Project { Name = "P1" });
        int typeId = DatabaseHelper.InsertResourceType("账号");
        var entry = new Entry
        {
            EntryKey = "test01",
            Value = DpapiEncryption.Encrypt("pass123"),
            ResourceTypeId = typeId,
            Notes = "测试账号"
        };
        int entryId = DatabaseHelper.InsertEntry(entry);
        Assert.True(entryId > 0);

        // Link to project
        DatabaseHelper.SetEntryProjects(entryId, new List<int> { projId });

        // Query by project
        var entries = DatabaseHelper.GetEntriesByProject(projId);
        Assert.Single(entries);
        Assert.Equal("test01", entries[0].EntryKey);
        Assert.Equal(typeId, entries[0].ResourceTypeId);

        // Update
        entry.Id = entryId;
        entry.EntryKey = "test02";
        DatabaseHelper.UpdateEntry(entry);
        var updated = DatabaseHelper.GetEntryById(entryId);
        Assert.Equal("test02", updated?.EntryKey);

        // Search
        var search = DatabaseHelper.SearchEntries("test02", projId);
        Assert.Single(search);

        // Delete
        DatabaseHelper.DeleteEntry(entryId);
        Assert.Null(DatabaseHelper.GetEntryById(entryId));
    }

    [Fact]
    public void Settings_GetSet()
    {
        DatabaseHelper.SetSetting("key1", "value1");
        Assert.Equal("value1", DatabaseHelper.GetSetting("key1"));
        Assert.Null(DatabaseHelper.GetSetting("nonexistent"));
    }

    [Fact]
    public void Entry_SortOrder_Persists()
    {
        int projId = DatabaseHelper.InsertProject(new Project { Name = "P" });
        int typeId = DatabaseHelper.InsertResourceType("账号");
        int e1 = DatabaseHelper.InsertEntry(new Entry { EntryKey = "a", Value = "x", ResourceTypeId = typeId });
        int e2 = DatabaseHelper.InsertEntry(new Entry { EntryKey = "b", Value = "y", ResourceTypeId = typeId });
        DatabaseHelper.SetEntryProjects(e1, new List<int> { projId });
        DatabaseHelper.SetEntryProjects(e2, new List<int> { projId });

        DatabaseHelper.UpdateEntrySortOrder(e1, projId, 10);
        DatabaseHelper.UpdateEntrySortOrder(e2, projId, 5);

        var entries = DatabaseHelper.GetEntriesByProject(projId);
        Assert.Equal("b", entries[0].EntryKey); // sort order 5 comes first
        Assert.Equal("a", entries[1].EntryKey); // sort order 10 comes second
    }
}
```

- [ ] **Step 2: Run test to verify it fails**

```bash
dotnet test TestTap.Tests/TestTap.Tests.csproj
```
Expected: Build error - `DatabaseHelper` not found.

- [ ] **Step 3: Implement DatabaseHelper**

File `TestTap/TestTap/Data/DatabaseHelper.cs`:
```csharp
using Microsoft.Data.Sqlite;

namespace TestTap.Data;

public static class DatabaseHelper
{
    private static string _dbPath = "";

    public static void Initialize(string dbPath)
    {
        _dbPath = dbPath;
        using var conn = GetConnection();
        conn.Open();

        const string createTables = @"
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
            );";

        using var cmd = new SqliteCommand(createTables, conn);
        cmd.ExecuteNonQuery();

        // Seed default resource types
        var seedTypes = new[] { "账号", "地址", "配置" };
        foreach (var name in seedTypes)
        {
            using var check = new SqliteCommand(
                "SELECT COUNT(*) FROM resource_types WHERE Name = @name", conn);
            check.Parameters.AddWithValue("@name", name);
            if ((long)check.ExecuteScalar()! == 0)
            {
                using var insert = new SqliteCommand(
                    "INSERT INTO resource_types (Name, CreatedAt) VALUES (@name, @now)", conn);
                insert.Parameters.AddWithValue("@name", name);
                insert.Parameters.AddWithValue("@now", DateTime.Now.ToString("O"));
                insert.ExecuteNonQuery();
            }
        }
    }

    private static SqliteConnection GetConnection()
    {
        return new SqliteConnection($"Data Source={_dbPath}");
    }

    // === Projects ===

    public static List<Project> GetAllProjects()
    {
        var result = new List<Project>();
        using var conn = GetConnection();
        conn.Open();
        using var cmd = new SqliteCommand(
            "SELECT Id, Name, Description, CreatedAt, SortOrder FROM projects ORDER BY SortOrder, Name", conn);
        using var rdr = cmd.ExecuteReader();
        while (rdr.Read())
        {
            result.Add(new Project
            {
                Id = rdr.GetInt32(0),
                Name = rdr.GetString(1),
                Description = rdr.IsDBNull(2) ? null : rdr.GetString(2),
                CreatedAt = rdr.GetString(3),
                SortOrder = rdr.GetInt32(4)
            });
        }
        return result;
    }

    public static Project? GetProjectById(int id)
    {
        using var conn = GetConnection();
        conn.Open();
        using var cmd = new SqliteCommand(
            "SELECT Id, Name, Description, CreatedAt, SortOrder FROM projects WHERE Id = @id", conn);
        cmd.Parameters.AddWithValue("@id", id);
        using var rdr = cmd.ExecuteReader();
        if (rdr.Read())
        {
            return new Project
            {
                Id = rdr.GetInt32(0),
                Name = rdr.GetString(1),
                Description = rdr.IsDBNull(2) ? null : rdr.GetString(2),
                CreatedAt = rdr.GetString(3),
                SortOrder = rdr.GetInt32(4)
            };
        }
        return null;
    }

    public static int InsertProject(Project project)
    {
        using var conn = GetConnection();
        conn.Open();
        using var cmd = new SqliteCommand(
            @"INSERT INTO projects (Name, Description, CreatedAt, SortOrder)
              VALUES (@name, @desc, @now, @order);
              SELECT last_insert_rowid();", conn);
        cmd.Parameters.AddWithValue("@name", project.Name);
        cmd.Parameters.AddWithValue("@desc", (object?)project.Description ?? DBNull.Value);
        cmd.Parameters.AddWithValue("@now", DateTime.Now.ToString("O"));
        cmd.Parameters.AddWithValue("@order", project.SortOrder);
        return Convert.ToInt32((long)cmd.ExecuteScalar()!);
    }

    public static bool UpdateProject(Project project)
    {
        using var conn = GetConnection();
        conn.Open();
        using var cmd = new SqliteCommand(
            "UPDATE projects SET Name = @name, Description = @desc, SortOrder = @order WHERE Id = @id", conn);
        cmd.Parameters.AddWithValue("@name", project.Name);
        cmd.Parameters.AddWithValue("@desc", (object?)project.Description ?? DBNull.Value);
        cmd.Parameters.AddWithValue("@order", project.SortOrder);
        cmd.Parameters.AddWithValue("@id", project.Id);
        return cmd.ExecuteNonQuery() > 0;
    }

    public static bool DeleteProject(int id)
    {
        using var conn = GetConnection();
        conn.Open();
        using var cmd = new SqliteCommand(
            "DELETE FROM entry_projects WHERE ProjectId = @id", conn);
        cmd.Parameters.AddWithValue("@id", id);
        cmd.ExecuteNonQuery();

        using var cmd2 = new SqliteCommand(
            "DELETE FROM projects WHERE Id = @id", conn);
        cmd2.Parameters.AddWithValue("@id", id);
        return cmd2.ExecuteNonQuery() > 0;
    }

    // === Resource Types ===

    public static List<ResourceType> GetAllResourceTypes()
    {
        var result = new List<ResourceType>();
        using var conn = GetConnection();
        conn.Open();
        using var cmd = new SqliteCommand(
            "SELECT Id, Name, CreatedAt FROM resource_types ORDER BY Id", conn);
        using var rdr = cmd.ExecuteReader();
        while (rdr.Read())
        {
            result.Add(new ResourceType
            {
                Id = rdr.GetInt32(0),
                Name = rdr.GetString(1),
                CreatedAt = rdr.GetString(2)
            });
        }
        return result;
    }

    public static int InsertResourceType(string name)
    {
        using var conn = GetConnection();
        conn.Open();
        using var cmd = new SqliteCommand(
            "INSERT INTO resource_types (Name, CreatedAt) VALUES (@name, @now); SELECT last_insert_rowid();", conn);
        cmd.Parameters.AddWithValue("@name", name);
        cmd.Parameters.AddWithValue("@now", DateTime.Now.ToString("O"));
        return Convert.ToInt32((long)cmd.ExecuteScalar()!);
    }

    public static bool DeleteResourceType(int id)
    {
        using var conn = GetConnection();
        conn.Open();
        // Delete entries of this type first
        using var cmd = new SqliteCommand("DELETE FROM entry_projects WHERE EntryId IN (SELECT Id FROM entries WHERE ResourceTypeId = @id)", conn);
        cmd.Parameters.AddWithValue("@id", id);
        cmd.ExecuteNonQuery();
        using var cmd2 = new SqliteCommand("DELETE FROM entries WHERE ResourceTypeId = @id", conn);
        cmd2.Parameters.AddWithValue("@id", id);
        cmd2.ExecuteNonQuery();
        using var cmd3 = new SqliteCommand("DELETE FROM resource_types WHERE Id = @id", conn);
        cmd3.Parameters.AddWithValue("@id", id);
        return cmd3.ExecuteNonQuery() > 0;
    }

    // === Entries ===

    public static Entry? GetEntryById(int id)
    {
        using var conn = GetConnection();
        conn.Open();
        using var cmd = new SqliteCommand(
            "SELECT Id, EntryKey, Value, ResourceTypeId, Notes, CreatedAt, UpdatedAt FROM entries WHERE Id = @id", conn);
        cmd.Parameters.AddWithValue("@id", id);
        using var rdr = cmd.ExecuteReader();
        if (rdr.Read())
        {
            return ReadEntry(rdr);
        }
        return null;
    }

    public static List<Entry> GetEntriesByProject(int projectId)
    {
        var result = new List<Entry>();
        using var conn = GetConnection();
        conn.Open();
        using var cmd = new SqliteCommand(
            @"SELECT e.Id, e.EntryKey, e.Value, e.ResourceTypeId, e.Notes, e.CreatedAt, e.UpdatedAt
              FROM entries e
              JOIN entry_projects ep ON e.Id = ep.EntryId
              WHERE ep.ProjectId = @pid
              ORDER BY ep.SortOrder, e.EntryKey", conn);
        cmd.Parameters.AddWithValue("@pid", projectId);
        using var rdr = cmd.ExecuteReader();
        while (rdr.Read())
            result.Add(ReadEntry(rdr));
        return result;
    }

    public static List<Entry> SearchEntries(string keyword, int? projectId = null)
    {
        var result = new List<Entry>();
        using var conn = GetConnection();
        conn.Open();
        var sql = @"SELECT DISTINCT e.Id, e.EntryKey, e.Value, e.ResourceTypeId, e.Notes, e.CreatedAt, e.UpdatedAt
                    FROM entries e";
        if (projectId.HasValue)
            sql += " JOIN entry_projects ep ON e.Id = ep.EntryId AND ep.ProjectId = @pid";
        sql += " WHERE e.EntryKey LIKE @kw OR e.Notes LIKE @kw ORDER BY e.EntryKey";

        using var cmd = new SqliteCommand(sql, conn);
        cmd.Parameters.AddWithValue("@kw", $"%{keyword}%");
        if (projectId.HasValue)
            cmd.Parameters.AddWithValue("@pid", projectId.Value);
        using var rdr = cmd.ExecuteReader();
        while (rdr.Read())
            result.Add(ReadEntry(rdr));
        return result;
    }

    public static int InsertEntry(Entry entry)
    {
        using var conn = GetConnection();
        conn.Open();
        var now = DateTime.Now.ToString("O");
        using var cmd = new SqliteCommand(
            @"INSERT INTO entries (EntryKey, Value, ResourceTypeId, Notes, CreatedAt, UpdatedAt)
              VALUES (@key, @val, @rtid, @notes, @now, @now);
              SELECT last_insert_rowid();", conn);
        cmd.Parameters.AddWithValue("@key", entry.EntryKey);
        cmd.Parameters.AddWithValue("@val", entry.Value);
        cmd.Parameters.AddWithValue("@rtid", entry.ResourceTypeId);
        cmd.Parameters.AddWithValue("@notes", (object?)entry.Notes ?? DBNull.Value);
        cmd.Parameters.AddWithValue("@now", now);
        return Convert.ToInt32((long)cmd.ExecuteScalar()!);
    }

    public static bool UpdateEntry(Entry entry)
    {
        using var conn = GetConnection();
        conn.Open();
        using var cmd = new SqliteCommand(
            @"UPDATE entries SET EntryKey = @key, Value = @val, ResourceTypeId = @rtid,
              Notes = @notes, UpdatedAt = @now WHERE Id = @id", conn);
        cmd.Parameters.AddWithValue("@key", entry.EntryKey);
        cmd.Parameters.AddWithValue("@val", entry.Value);
        cmd.Parameters.AddWithValue("@rtid", entry.ResourceTypeId);
        cmd.Parameters.AddWithValue("@notes", (object?)entry.Notes ?? DBNull.Value);
        cmd.Parameters.AddWithValue("@now", DateTime.Now.ToString("O"));
        cmd.Parameters.AddWithValue("@id", entry.Id);
        return cmd.ExecuteNonQuery() > 0;
    }

    public static bool DeleteEntry(int id)
    {
        using var conn = GetConnection();
        conn.Open();
        using var cmd = new SqliteCommand("DELETE FROM entry_projects WHERE EntryId = @id", conn);
        cmd.Parameters.AddWithValue("@id", id);
        cmd.ExecuteNonQuery();
        using var cmd2 = new SqliteCommand("DELETE FROM entries WHERE Id = @id", conn);
        cmd2.Parameters.AddWithValue("@id", id);
        return cmd2.ExecuteNonQuery() > 0;
    }

    // === Entry-Project Association + Sort ===

    public static List<int> GetProjectIdsForEntry(int entryId)
    {
        var result = new List<int>();
        using var conn = GetConnection();
        conn.Open();
        using var cmd = new SqliteCommand(
            "SELECT ProjectId FROM entry_projects WHERE EntryId = @eid ORDER BY SortOrder", conn);
        cmd.Parameters.AddWithValue("@eid", entryId);
        using var rdr = cmd.ExecuteReader();
        while (rdr.Read())
            result.Add(rdr.GetInt32(0));
        return result;
    }

    public static void SetEntryProjects(int entryId, List<int> projectIds)
    {
        using var conn = GetConnection();
        conn.Open();
        using var tx = conn.BeginTransaction();
        using var del = new SqliteCommand(
            "DELETE FROM entry_projects WHERE EntryId = @eid", conn, tx);
        del.Parameters.AddWithValue("@eid", entryId);
        del.ExecuteNonQuery();

        for (int i = 0; i < projectIds.Count; i++)
        {
            using var ins = new SqliteCommand(
                "INSERT INTO entry_projects (EntryId, ProjectId, SortOrder) VALUES (@eid, @pid, @so)", conn, tx);
            ins.Parameters.AddWithValue("@eid", entryId);
            ins.Parameters.AddWithValue("@pid", projectIds[i]);
            ins.Parameters.AddWithValue("@so", i);
            ins.ExecuteNonQuery();
        }
        tx.Commit();
    }

    public static bool UpdateEntrySortOrder(int entryId, int projectId, int sortOrder)
    {
        using var conn = GetConnection();
        conn.Open();
        using var cmd = new SqliteCommand(
            "UPDATE entry_projects SET SortOrder = @so WHERE EntryId = @eid AND ProjectId = @pid", conn);
        cmd.Parameters.AddWithValue("@so", sortOrder);
        cmd.Parameters.AddWithValue("@eid", entryId);
        cmd.Parameters.AddWithValue("@pid", projectId);
        return cmd.ExecuteNonQuery() > 0;
    }

    // === Settings ===

    public static string? GetSetting(string key)
    {
        using var conn = GetConnection();
        conn.Open();
        using var cmd = new SqliteCommand(
            "SELECT Value FROM settings WHERE Key = @key", conn);
        cmd.Parameters.AddWithValue("@key", key);
        return cmd.ExecuteScalar() as string;
    }

    public static void SetSetting(string key, string value)
    {
        using var conn = GetConnection();
        conn.Open();
        using var cmd = new SqliteCommand(
            @"INSERT INTO settings (Key, Value) VALUES (@key, @val)
              ON CONFLICT(Key) DO UPDATE SET Value = @val", conn);
        cmd.Parameters.AddWithValue("@key", key);
        cmd.Parameters.AddWithValue("@val", value);
        cmd.ExecuteNonQuery();
    }

    private static Entry ReadEntry(SqliteDataReader rdr)
    {
        return new Entry
        {
            Id = rdr.GetInt32(0),
            EntryKey = rdr.GetString(1),
            Value = rdr.GetString(2),
            ResourceTypeId = rdr.GetInt32(3),
            Notes = rdr.IsDBNull(4) ? null : rdr.GetString(4),
            CreatedAt = rdr.GetString(5),
            UpdatedAt = rdr.GetString(6)
        };
    }
}
```

- [ ] **Step 4: Run test to verify it passes**

```bash
dotnet test TestTap.Tests/TestTap.Tests.csproj
```
Expected: All 11 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add TestTap/TestTap/Data/DatabaseHelper.cs TestTap/TestTap.Tests/DatabaseHelperTests.cs
git commit -m "feat: add SQLite database helper with full CRUD"
```

---

### Task 6: ConfigManager

**Files:**
- Create: `TestTap/TestTap/Helpers/ConfigManager.cs`
- Create: `TestTap/TestTap.Tests/ConfigManagerTests.cs`

- [ ] **Step 1: Write the failing test**

File `TestTap/TestTap.Tests/ConfigManagerTests.cs`:
```csharp
using Xunit;
using TestTap.Helpers;

namespace TestTap.Tests;

public class ConfigManagerTests
{
    [Fact]
    public void Load_Returns_Defaults_When_File_Not_Exists()
    {
        var config = ConfigManager.Load("nonexistent_config.json");
        Assert.Equal("Control|Shift", config.HotkeyModifiers);
        Assert.Equal("T", config.HotkeyKey);
        Assert.Equal(15, config.AutoLockTimeoutMinutes);
        Assert.True(config.StartMinimized);
        Assert.True(config.ConfirmDelete);
        Assert.Equal(700, config.WindowWidth);
        Assert.Equal(500, config.WindowHeight);
    }

    [Fact]
    public void Save_Then_Load_Roundtrip()
    {
        var path = Path.GetTempFileName() + ".json";
        try
        {
            var original = new Config
            {
                HotkeyModifiers = "Alt",
                HotkeyKey = "Q",
                AutoLockTimeoutMinutes = 30,
                StartMinimized = false,
                ConfirmDelete = false,
                WindowWidth = 800,
                WindowHeight = 600
            };
            ConfigManager.Save(path, original);
            var loaded = ConfigManager.Load(path);
            Assert.Equal(original.HotkeyModifiers, loaded.HotkeyModifiers);
            Assert.Equal(original.HotkeyKey, loaded.HotkeyKey);
            Assert.Equal(original.AutoLockTimeoutMinutes, loaded.AutoLockTimeoutMinutes);
            Assert.Equal(original.StartMinimized, loaded.StartMinimized);
            Assert.Equal(original.ConfirmDelete, loaded.ConfirmDelete);
            Assert.Equal(original.WindowWidth, loaded.WindowWidth);
            Assert.Equal(original.WindowHeight, loaded.WindowHeight);
        }
        finally
        {
            if (File.Exists(path)) File.Delete(path);
        }
    }
}
```

- [ ] **Step 2: Run test to verify it fails**

```bash
dotnet test TestTap.Tests/TestTap.Tests.csproj
```
Expected: Build error - `ConfigManager` or `Config` not found.

- [ ] **Step 3: Implement ConfigManager**

File `TestTap/TestTap/Helpers/ConfigManager.cs`:
```csharp
using System.Text.Json;

namespace TestTap.Helpers;

public class Config
{
    public string HotkeyModifiers { get; set; } = "Control|Shift";
    public string HotkeyKey { get; set; } = "T";
    public int AutoLockTimeoutMinutes { get; set; } = 15;
    public bool StartMinimized { get; set; } = true;
    public bool ConfirmDelete { get; set; } = true;
    public int WindowWidth { get; set; } = 700;
    public int WindowHeight { get; set; } = 500;
}

public static class ConfigManager
{
    public static Config Load(string path)
    {
        try
        {
            if (File.Exists(path))
            {
                var json = File.ReadAllText(path);
                var options = new JsonSerializerOptions
                {
                    ReadCommentHandling = JsonCommentHandling.Skip
                };
                return JsonSerializer.Deserialize<Config>(json, options) ?? new Config();
            }
        }
        catch { /* fall through to defaults */ }
        // Write default config template with documentation comments
        EnsureDefaultConfig(path);
        return new Config();
    }

    public static void Save(string path, Config config)
    {
        var dir = Path.GetDirectoryName(path);
        if (!string.IsNullOrEmpty(dir) && !Directory.Exists(dir))
            Directory.CreateDirectory(dir);

        var json = JsonSerializer.Serialize(config, new JsonSerializerOptions { WriteIndented = true });
        File.WriteAllText(path, json);
    }

    private static void EnsureDefaultConfig(string path)
    {
        if (File.Exists(path)) return;
        var dir = Path.GetDirectoryName(path);
        if (!string.IsNullOrEmpty(dir) && !Directory.Exists(dir))
            Directory.CreateDirectory(dir);

        // Write a readable config template — System.Text.Json uses // comments
        // which are valid per the JSONC format and supported by .NET 8's JsonCommentHandling.
        var template = """"
{
  // 快捷键修饰键组合，用 | 分隔。可选值: Control, Shift, Alt, Windows
  "HotkeyModifiers": "Control|Shift",
  // 快捷键主键字符。可选值: A-Z, F1-F12
  "HotkeyKey": "T",
  // 自动锁定超时（分钟），无操作后自动锁定。设为 0 禁用自动锁定
  "AutoLockTimeoutMinutes": 15,
  // 启动后直接隐藏到系统托盘，不显示主窗口
  "StartMinimized": true,
  // 删除条目或项目时弹出确认对话框
  "ConfirmDelete": true,
  // 主窗口初始宽度（像素）
  "WindowWidth": 700,
  // 主窗口初始高度（像素）
  "WindowHeight": 500
}
"""";

        File.WriteAllText(path, template);
    }
}
```

- [ ] **Step 4: Run test to verify it passes**

```bash
dotnet test TestTap.Tests/TestTap.Tests.csproj
```
Expected: All tests PASS.

- [ ] **Step 5: Commit**

```bash
git add TestTap/TestTap/Helpers/ConfigManager.cs TestTap/TestTap.Tests/ConfigManagerTests.cs
git commit -m "feat: add JSON config manager with defaults"
```

---

### Task 7: AuthForm + SetupForm (Password UI)

**Files:**
- Create: `TestTap/TestTap/Forms/AuthForm.cs`
- Create: `TestTap/TestTap/Forms/AuthForm.Designer.cs`
- Create: `TestTap/TestTap/Forms/SetupForm.cs`
- Create: `TestTap/TestTap/Forms/SetupForm.Designer.cs`

- [ ] **Step 1: Create AuthForm (password verification)**

File `TestTap/TestTap/Forms/AuthForm.cs`:
```csharp
namespace TestTap.Forms;

public partial class AuthForm : Form
{
    private int _failedAttempts;

    public AuthForm()
    {
        InitializeComponent();
        txtPassword.KeyPress += (s, e) =>
        {
            if (e.KeyChar == (char)Keys.Enter)
                btnOK_Click(s, e);
        };
    }

    private void btnOK_Click(object? sender, EventArgs? e)
    {
        var storedHash = DatabaseHelper.GetSetting("password_hash");
        var storedSalt = DatabaseHelper.GetSetting("password_salt");
        if (storedHash == null || storedSalt == null)
        {
            DialogResult = DialogResult.OK;
            Close();
            return;
        }

        var lockUntilStr = DatabaseHelper.GetSetting("lock_until");
        if (lockUntilStr != null && DateTime.TryParse(lockUntilStr, out var lockUntil) && lockUntil > DateTime.Now)
        {
            MessageBox.Show("尝试次数过多，请稍后再试。", "已锁定", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            Application.Exit();
            return;
        }

        if (PasswordHasher.VerifyPassword(txtPassword.Text, storedHash, storedSalt))
        {
            DatabaseHelper.SetSetting("failed_attempts", "0");
            DatabaseHelper.SetSetting("lock_until", "");
            DialogResult = DialogResult.OK;
            Close();
        }
        else
        {
            _failedAttempts++;
            DatabaseHelper.SetSetting("failed_attempts", _failedAttempts.ToString());
            int remaining = 5 - _failedAttempts;
            if (remaining <= 0)
            {
                DatabaseHelper.SetSetting("lock_until", DateTime.Now.AddMinutes(3).ToString("O"));
                MessageBox.Show("连续失败次数过多，程序已锁定3分钟。", "已锁定", MessageBoxButtons.OK, MessageBoxIcon.Warning);
                Application.Exit();
            }
            else
            {
                lblError.Text = $"密码错误，还剩 {remaining} 次尝试";
                lblError.Visible = true;
            }
        }
    }

    private void btnExit_Click(object? sender, EventArgs? e)
    {
        Application.Exit();
    }
}
```

File `TestTap/TestTap/Forms/AuthForm.Designer.cs`:
```csharp
namespace TestTap.Forms;

partial class AuthForm
{
    private System.ComponentModel.IContainer? components = null;
    private TextBox txtPassword = null!;
    private Button btnOK = null!;
    private Button btnExit = null!;
    private Label lblError = null!;
    private Label lblTitle = null!;

    protected override void Dispose(bool disposing)
    {
        if (disposing && components != null) components.Dispose();
        base.Dispose(disposing);
    }

    private void InitializeComponent()
    {
        txtPassword = new TextBox();
        btnOK = new Button();
        btnExit = new Button();
        lblError = new Label();
        lblTitle = new Label();
        SuspendLayout();

        lblTitle.Text = "请输入应用密码";
        lblTitle.TextAlign = ContentAlignment.MiddleCenter;
        lblTitle.Size = new Size(300, 24);
        lblTitle.Location = new Point(30, 20);
        lblTitle.Font = new Font(lblTitle.Font.FontFamily, 12);

        lblError.Text = "";
        lblError.ForeColor = Color.Red;
        lblError.Size = new Size(300, 20);
        lblError.Location = new Point(30, 110);
        lblError.Visible = false;

        txtPassword.PasswordChar = '*';
        txtPassword.Size = new Size(300, 24);
        txtPassword.Location = new Point(30, 50);

        btnOK.Text = "确定";
        btnOK.Size = new Size(80, 30);
        btnOK.Location = new Point(80, 80);
        btnOK.Click += btnOK_Click;

        btnExit.Text = "退出";
        btnExit.Size = new Size(80, 30);
        btnExit.Location = new Point(200, 80);
        btnExit.Click += btnExit_Click;

        AutoScaleMode = AutoScaleMode.Font;
        ClientSize = new Size(360, 150);
        FormBorderStyle = FormBorderStyle.FixedSingle;
        MaximizeBox = false;
        MinimizeBox = false;
        StartPosition = FormStartPosition.CenterScreen;
        Text = "TestTap - 身份验证";
        Controls.AddRange(new Control[] { lblTitle, txtPassword, btnOK, btnExit, lblError });
        ResumeLayout(false);
        PerformLayout();
    }
}
```

- [ ] **Step 2: Create SetupForm (first-time password setup)**

File `TestTap/TestTap/Forms/SetupForm.cs`:
```csharp
namespace TestTap.Forms;

public partial class SetupForm : Form
{
    public SetupForm()
    {
        InitializeComponent();
        txtNewPassword.TextChanged += UpdateStrength;
        txtConfirmPassword.TextChanged += UpdateStrength;
    }

    private void UpdateStrength(object? sender, EventArgs? e)
    {
        var pw = txtNewPassword.Text;
        if (pw.Length < 6)
            lblStrength.Text = "强度：弱";
        else if (pw.Length >= 8 && pw.Any(char.IsUpper) && pw.Any(char.IsLower)
                 && pw.Any(char.IsDigit) && pw.Any(c => !char.IsLetterOrDigit(c)))
            lblStrength.Text = "强度：强";
        else if (pw.Length >= 6 && pw.Any(char.IsLetter) && pw.Any(char.IsDigit))
            lblStrength.Text = "强度：中";
        else
            lblStrength.Text = "强度：弱";
    }

    private void btnOK_Click(object? sender, EventArgs? e)
    {
        var pw = txtNewPassword.Text;
        if (pw.Length < 6)
        {
            MessageBox.Show("密码长度至少6位。", "密码太弱", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            return;
        }
        if (pw != txtConfirmPassword.Text)
        {
            MessageBox.Show("两次密码输入不一致。", "密码不匹配", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            return;
        }

        var (hash, salt) = PasswordHasher.CreateHash(pw);
        DatabaseHelper.SetSetting("password_hash", hash);
        DatabaseHelper.SetSetting("password_salt", salt);
        DatabaseHelper.SetSetting("failed_attempts", "0");
        DialogResult = DialogResult.OK;
        Close();
    }

    private void btnCancel_Click(object? sender, EventArgs? e)
    {
        Application.Exit();
    }
}
```

File `TestTap/TestTap/Forms/SetupForm.Designer.cs`:
```csharp
namespace TestTap.Forms;

partial class SetupForm
{
    private System.ComponentModel.IContainer? components = null;
    private TextBox txtNewPassword = null!;
    private TextBox txtConfirmPassword = null!;
    private Label lblStrength = null!;
    private Button btnOK = null!;
    private Button btnCancel = null!;

    protected override void Dispose(bool disposing)
    {
        if (disposing && components != null) components.Dispose();
        base.Dispose(disposing);
    }

    private void InitializeComponent()
    {
        txtNewPassword = new TextBox();
        txtConfirmPassword = new TextBox();
        lblStrength = new Label();
        btnOK = new Button();
        btnCancel = new Button();

        SuspendLayout();

        var lblNew = new Label { Text = "新密码：", Location = new Point(30, 20), Size = new Size(80, 24) };
        var lblConfirm = new Label { Text = "确认密码：", Location = new Point(30, 55), Size = new Size(80, 24) };

        txtNewPassword.PasswordChar = '*';
        txtNewPassword.Location = new Point(120, 18);
        txtNewPassword.Size = new Size(220, 24);

        txtConfirmPassword.PasswordChar = '*';
        txtConfirmPassword.Location = new Point(120, 53);
        txtConfirmPassword.Size = new Size(220, 24);

        lblStrength.Location = new Point(120, 83);
        lblStrength.Size = new Size(220, 20);

        btnOK.Text = "确定";
        btnOK.Location = new Point(80, 115);
        btnOK.Size = new Size(80, 30);
        btnOK.Click += btnOK_Click;

        btnCancel.Text = "取消";
        btnCancel.Location = new Point(200, 115);
        btnCancel.Size = new Size(80, 30);
        btnCancel.Click += btnCancel_Click;

        AutoScaleMode = AutoScaleMode.Font;
        ClientSize = new Size(380, 165);
        FormBorderStyle = FormBorderStyle.FixedSingle;
        MaximizeBox = false;
        MinimizeBox = false;
        StartPosition = FormStartPosition.CenterScreen;
        Text = "TestTap - 设置密码";
        Controls.AddRange(new Control[] { lblNew, lblConfirm, txtNewPassword, txtConfirmPassword, lblStrength, btnOK, btnCancel });
        ResumeLayout(false);
        PerformLayout();
    }
}
```

- [ ] **Step 3: Build to verify no errors**

```bash
dotnet build TestTap/TestTap.csproj
```
Expected: Build succeeds.

- [ ] **Step 4: Commit**

```bash
git add TestTap/TestTap/Forms/AuthForm.cs TestTap/TestTap/Forms/AuthForm.Designer.cs
git add TestTap/TestTap/Forms/SetupForm.cs TestTap/TestTap/Forms/SetupForm.Designer.cs
git commit -m "feat: add auth and setup password forms"
```

---

### Task 8: MainForm (Project List + Resource Panels + Entries)

**Files:**
- Create: `TestTap/TestTap/Forms/MainForm.cs`
- Create: `TestTap/TestTap/Forms/MainForm.Designer.cs`

- [ ] **Step 1: Create MainForm (the central window)**

File `TestTap/TestTap/Forms/MainForm.cs`:
```csharp
using System.Runtime.InteropServices;

namespace TestTap.Forms;

public partial class MainForm : Form
{
    private Config _config = null!;
    private int? _currentProjectId;
    private readonly Dictionary<int, string> _typeNames = new();
    private FlowLayoutPanel _entryPanel = null!;

    public MainForm()
    {
        InitializeComponent();
    }

    public void Initialize(Config config)
    {
        _config = config;
        ClientSize = new Size(config.WindowWidth, config.WindowHeight);
        LoadProjects();
        LoadResourceTypes();
        if (lstProjects.Items.Count > 0)
            lstProjects.SelectedIndex = 0;
    }

    private void LoadResourceTypes()
    {
        _typeNames.Clear();
        foreach (var rt in DatabaseHelper.GetAllResourceTypes())
            _typeNames[rt.Id] = rt.Name;
    }

    private void LoadProjects()
    {
        lstProjects.Items.Clear();
        lstProjects.Items.Add("全部条目");
        foreach (var p in DatabaseHelper.GetAllProjects())
            lstProjects.Items.Add(p);
        lstProjects.DisplayMember = "Name";
    }

    private void lstProjects_SelectedIndexChanged(object? sender, EventArgs? e)
    {
        if (lstProjects.SelectedItem is Project proj)
        {
            _currentProjectId = proj.Id;
            RefreshEntries();
        }
        else if (lstProjects.SelectedItem is string s && s == "全部条目")
        {
            _currentProjectId = null;
            RefreshEntries();
        }
    }

    private void RefreshEntries()
    {
        LoadResourceTypes();
        _entryPanel.Controls.Clear();

        var entries = _currentProjectId.HasValue
            ? DatabaseHelper.GetEntriesByProject(_currentProjectId.Value)
            : DatabaseHelper.SearchEntries("");

        // Group by resource type
        var groups = entries.GroupBy(e => e.ResourceTypeId)
            .OrderBy(g => _typeNames.GetValueOrDefault(g.Key, "其他"));

        foreach (var group in groups)
        {
            var typeName = _typeNames.GetValueOrDefault(group.Key, $"类型{group.Key}");
            var groupBox = new GroupBox
            {
                Text = typeName,
                Dock = DockStyle.Top,
                AutoSize = true
            };

            var innerPanel = new FlowLayoutPanel
            {
                FlowDirection = FlowDirection.TopDown,
                Dock = DockStyle.Top,
                AutoSize = true,
                Padding = new Padding(5)
            };

            foreach (var entry in group.OrderBy(e => e.EntryKey))
            {
                var itemPanel = new Panel
                {
                    Size = new Size(_entryPanel.Width - 40, 28),
                    BorderStyle = BorderStyle.None,
                    Tag = entry
                };

                var keyLabel = new Label
                {
                    Text = entry.EntryKey,
                    Location = new Point(5, 4),
                    AutoSize = true,
                    Font = new Font(Font.FontFamily, 10, FontStyle.Bold)
                };
                itemPanel.Controls.Add(keyLabel);

                var valLabel = new Label
                {
                    Text = typeName == "地址" ? entry.Value : "●●●●●●",
                    Location = new Point(keyLabel.Right + 15, 4),
                    AutoSize = true,
                    ForeColor = Color.Gray
                };

                // Decrypt for display
                try
                {
                    var decrypted = DpapiEncryption.Decrypt(entry.Value);
                    valLabel.Text = typeName == "地址" ? decrypted : "●●●●●●";
                    if (typeName == "配置")
                    {
                        valLabel.Text = decrypted.Length > 40
                            ? decrypted[..40] + "..." : decrypted;
                    }
                    valLabel.Tag = decrypted; // store decrypted value for copy
                }
                catch { valLabel.Text = "[解密失败]"; }

                itemPanel.Controls.Add(valLabel);

                itemPanel.MouseClick += (s, e) =>
                {
                    if (e.Button == MouseButtons.Right)
                    {
                        if (s is Panel p && p.Tag is Entry clickedEntry)
                            ShowEntryContextMenu(clickedEntry);
                    }
                };
                itemPanel.MouseEnter += (s, e) => itemPanel.BackColor = Color.FromArgb(240, 240, 240);
                itemPanel.MouseLeave += (s, e) => itemPanel.BackColor = SystemColors.Control;

                if (_currentProjectId.HasValue)
                {
                    int projId = _currentProjectId.Value;
                    itemPanel.MouseDoubleClick += (s, e) =>
                    {
                        if (typeName == "地址" && valLabel.Tag is string url && !string.IsNullOrEmpty(url))
                        {
                            try { System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(url) { UseShellExecute = true }); }
                            catch { }
                        }
                    };
                }

                innerPanel.Controls.Add(itemPanel);
            }

            groupBox.Controls.Add(innerPanel);
            _entryPanel.Controls.Add(groupBox);
        }
    }

    private void ShowEntryContextMenu(Entry entry)
    {
        var decrypted = DpapiEncryption.Decrypt(entry.Value);
        var menu = new ContextMenuStrip();
        menu.Items.Add("复制", null, (s, e) =>
        {
            Clipboard.SetText($"{entry.EntryKey}\t{decrypted}");
        });
        menu.Items.Add("编辑", null, (s, e) =>
        {
            using var form = new EntryForm();
            form.LoadEntry(entry);
            if (form.ShowDialog() == DialogResult.OK)
                RefreshEntries();
        });
        menu.Items.Add("删除", null, (s, e) =>
        {
            if (_config.ConfirmDelete)
            {
                if (MessageBox.Show($"确定删除「{entry.EntryKey}」？", "确认删除",
                    MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes)
                    return;
            }
            DatabaseHelper.DeleteEntry(entry.Id);
            RefreshEntries();
        });
        menu.Show(Cursor.Position);
    }

    private void btnAddEntry_Click(object? sender, EventArgs? e)
    {
        if (_currentProjectId == null)
        {
            MessageBox.Show("请先选择一个项目。", "提示", MessageBoxButtons.OK, MessageBoxIcon.Information);
            return;
        }
        using var form = new EntryForm();
        form.SetProject(_currentProjectId.Value);
        if (form.ShowDialog() == DialogResult.OK)
            RefreshEntries();
    }

    private void btnAddProject_Click(object? sender, EventArgs? e)
    {
        var name = Microsoft.VisualBasic.Interaction.InputBox("请输入项目名称：", "新增项目", "");
        if (!string.IsNullOrWhiteSpace(name))
        {
            try
            {
                DatabaseHelper.InsertProject(new Project { Name = name.Trim() });
                LoadProjects();
            }
            catch (Exception ex)
            {
                MessageBox.Show($"创建失败：{ex.Message}", "错误", MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }
    }

    private void btnManageTypes_Click(object? sender, EventArgs? e)
    {
        using var form = new ManageTypesForm();
        form.ShowDialog();
        RefreshEntries();
    }

    public void ShowAndFocusSearch()
    {
        Show();
        Activate();
        txtSearch.Focus();
        txtSearch.SelectAll();
    }

    private void txtSearch_TextChanged(object? sender, EventArgs? e)
    {
        // Real-time search filtering - debounce in WndProc or use timer
        searchTimer.Stop();
        searchTimer.Start();
    }

    private void searchTimer_Tick(object? sender, EventArgs? e)
    {
        searchTimer.Stop();
        RefreshEntries();
    }

    private void MainForm_FormClosing(object? sender, FormClosingEventArgs? e)
    {
        if (e.CloseReason == CloseReason.UserClosing)
        {
            e.Cancel = true;
            Hide();
        }
    }
}
```

File `TestTap/TestTap/Forms/MainForm.Designer.cs`:
```csharp
namespace TestTap.Forms;

partial class MainForm
{
    private System.ComponentModel.IContainer? components = null;
    private ListBox lstProjects = null!;
    private TextBox txtSearch = null!;
    private Button btnAddEntry = null!;
    private Button btnAddProject = null!;
    private Button btnManageTypes = null!;
    private Label lblStatus = null!;
    private Timer searchTimer = null!;
    private Panel leftPanel = null!;
    private Panel rightPanel = null!;
    private Panel headerPanel = null!;

    protected override void Dispose(bool disposing)
    {
        if (disposing && components != null) components.Dispose();
        base.Dispose(disposing);
    }

    private void InitializeComponent()
    {
        components = new System.ComponentModel.Container();
        leftPanel = new Panel();
        rightPanel = new Panel();
        headerPanel = new Panel();
        lstProjects = new ListBox();
        txtSearch = new TextBox();
        btnAddEntry = new Button();
        btnAddProject = new Button();
        btnManageTypes = new Button();
        lblStatus = new Label();
        searchTimer = new Timer(components);
        _entryPanel = new FlowLayoutPanel();
        leftPanel.SuspendLayout();
        rightPanel.SuspendLayout();
        SuspendLayout();

        // Search box
        txtSearch.Location = new Point(5, 5);
        txtSearch.Size = new Size(190, 24);
        txtSearch.TextChanged += txtSearch_TextChanged;

        // Project list
        lstProjects.Location = new Point(5, 35);
        lstProjects.Size = new Size(190, 200);
        lstProjects.SelectedIndexChanged += lstProjects_SelectedIndexChanged;

        btnAddProject.Text = "+ 新项目";
        btnAddProject.Location = new Point(5, 240);
        btnAddProject.Size = new Size(90, 28);
        btnAddProject.Click += btnAddProject_Click;

        btnManageTypes.Text = "管理类型";
        btnManageTypes.Location = new Point(100, 240);
        btnManageTypes.Size = new Size(95, 28);
        btnManageTypes.Click += btnManageTypes_Click;

        leftPanel.Controls.AddRange(new Control[] { txtSearch, lstProjects, btnAddProject, btnManageTypes });
        leftPanel.Dock = DockStyle.Left;
        leftPanel.Width = 200;
        leftPanel.Padding = new Padding(5);

        // Right side: header + entries
        headerPanel = new Panel { Dock = DockStyle.Top, Height = 35 };
        btnAddEntry.Text = "+ 新增";
        btnAddEntry.Location = new Point(5, 5);
        btnAddEntry.Size = new Size(80, 26);
        btnAddEntry.Click += btnAddEntry_Click;
        headerPanel.Controls.Add(btnAddEntry);

        _entryPanel.Dock = DockStyle.Fill;
        _entryPanel.AutoScroll = true;
        _entryPanel.FlowDirection = FlowDirection.TopDown;

        lblStatus.Dock = DockStyle.Bottom;
        lblStatus.Height = 24;
        lblStatus.TextAlign = ContentAlignment.MiddleLeft;
        lblStatus.Padding = new Padding(5, 0, 0, 0);

        rightPanel.Controls.Add(_entryPanel);
        rightPanel.Controls.Add(headerPanel);
        rightPanel.Controls.Add(lblStatus);
        rightPanel.Dock = DockStyle.Fill;

        Controls.Add(rightPanel);
        Controls.Add(leftPanel);

        searchTimer.Interval = 300;
        searchTimer.Tick += searchTimer_Tick;

        AutoScaleMode = AutoScaleMode.Font;
        ClientSize = new Size(700, 500);
        KeyPreview = true;
        Text = "TestTap";
        FormClosing += MainForm_FormClosing;

        leftPanel.ResumeLayout(false);
        leftPanel.PerformLayout();
        rightPanel.ResumeLayout(false);
        ResumeLayout(false);
    }
}
```

- [ ] **Step 2: Add reference to Microsoft.VisualBasic for InputBox**

The `InputBox` method requires a reference to `Microsoft.VisualBasic`. But this adds bloat. Instead, let's replace it with a simple custom dialog.

Actually, for NativeAOT, Microsoft.VisualBasic might cause issues. Let me replace `InputBox` with a simple prompt.

Replace in `MainForm.cs` the `btnAddProject_Click`:
```csharp
private void btnAddProject_Click(object? sender, EventArgs? e)
{
    using var prompt = new Form
    {
        Width = 350,
        Height = 150,
        FormBorderStyle = FormBorderStyle.FixedDialog,
        Text = "新增项目",
        StartPosition = FormStartPosition.CenterParent,
        MaximizeBox = false,
        MinimizeBox = false
    };
    var lbl = new Label { Left = 15, Top = 20, Text = "项目名称：" };
    var tb = new TextBox { Left = 15, Top = 45, Width = 300 };
    var btn = new Button { Text = "确定", Left = 150, Top = 75, Width = 80, DialogResult = DialogResult.OK };
    prompt.Controls.AddRange(new Control[] { lbl, tb, btn });
    prompt.AcceptButton = btn;
    if (prompt.ShowDialog() == DialogResult.OK && !string.IsNullOrWhiteSpace(tb.Text))
    {
        try
        {
            DatabaseHelper.InsertProject(new Project { Name = tb.Text.Trim() });
            LoadProjects();
        }
        catch (Exception ex)
        {
            MessageBox.Show($"创建失败：{ex.Message}", "错误", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }
}
```

- [ ] **Step 3: Build to verify**

```bash
dotnet build TestTap/TestTap.csproj
```
Expected: Build succeeds.

- [ ] **Step 4: Commit**

```bash
git add TestTap/TestTap/Forms/MainForm.cs TestTap/TestTap/Forms/MainForm.Designer.cs
git commit -m "feat: add main form with project list and entry panels"
```

---

### Task 9: EntryForm (Add/Edit Entry)

**Files:**
- Create: `TestTap/TestTap/Forms/EntryForm.cs`
- Create: `TestTap/TestTap/Forms/EntryForm.Designer.cs`

- [ ] **Step 1: Create EntryForm**

File `TestTap/TestTap/Forms/EntryForm.cs`:
```csharp
namespace TestTap.Forms;

public partial class EntryForm : Form
{
    private int? _editingEntryId;
    private List<int> _selectedProjectIds = new();

    public EntryForm()
    {
        InitializeComponent();
        LoadResourceTypes();
        LoadProjects();
    }

    public void SetProject(int projectId)
    {
        _selectedProjectIds = new List<int> { projectId };
        UpdateProjectCheckboxes();
    }

    public void LoadEntry(Entry entry)
    {
        _editingEntryId = entry.Id;
        Text = "编辑条目";
        cmbType.SelectedValue = entry.ResourceTypeId;
        txtKey.Text = entry.EntryKey;
        try { txtValue.Text = DpapiEncryption.Decrypt(entry.Value); }
        catch { txtValue.Text = entry.Value; }
        txtNotes.Text = entry.Notes;
        _selectedProjectIds = DatabaseHelper.GetProjectIdsForEntry(entry.Id);
        UpdateProjectCheckboxes();
    }

    private void LoadResourceTypes()
    {
        var types = DatabaseHelper.GetAllResourceTypes();
        cmbType.DataSource = types;
        cmbType.DisplayMember = "Name";
        cmbType.ValueMember = "Id";
        cmbType.DropDownStyle = ComboBoxStyle.DropDown;
    }

    private void LoadProjects()
    {
        var projects = DatabaseHelper.GetAllProjects();
        flpProjects.Controls.Clear();
        foreach (var p in projects)
        {
            var cb = new CheckBox
            {
                Text = p.Name,
                Tag = p.Id,
                AutoSize = true,
                Checked = _selectedProjectIds.Contains(p.Id)
            };
            cb.CheckedChanged += (s, e) => UpdateSelectedProjects();
            flpProjects.Controls.Add(cb);
        }
    }

    private void UpdateProjectCheckboxes()
    {
        foreach (CheckBox cb in flpProjects.Controls)
        {
            if (cb.Tag is int id)
                cb.Checked = _selectedProjectIds.Contains(id);
        }
    }

    private void UpdateSelectedProjects()
    {
        _selectedProjectIds = flpProjects.Controls
            .OfType<CheckBox>()
            .Where(cb => cb.Checked && cb.Tag is int)
            .Select(cb => (int)cb.Tag!)
            .ToList();
    }

    private void chkShowPassword_CheckedChanged(object? sender, EventArgs? e)
    {
        txtValue.PasswordChar = chkShowPassword.Checked ? '\0' : '*';
    }

    private void btnSave_Click(object? sender, EventArgs? e)
    {
        if (string.IsNullOrWhiteSpace(txtKey.Text))
        {
            MessageBox.Show("请输入标识名。", "提示", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            return;
        }
        if (string.IsNullOrWhiteSpace(txtValue.Text))
        {
            MessageBox.Show("请输入内容。", "提示", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            return;
        }
        if (cmbType.SelectedValue == null)
        {
            MessageBox.Show("请选择或输入资源类型。", "提示", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            return;
        }

        int typeId;
        if (cmbType.SelectedValue is int existingTypeId)
        {
            typeId = existingTypeId;
        }
        else
        {
            // New type typed in
            var newName = cmbType.Text.Trim();
            if (string.IsNullOrEmpty(newName))
            {
                MessageBox.Show("请输入资源类型名称。", "提示", MessageBoxButtons.OK, MessageBoxIcon.Warning);
                return;
            }
            try { typeId = DatabaseHelper.InsertResourceType(newName); }
            catch
            {
                // Type might already exist - look it up
                var existing = DatabaseHelper.GetAllResourceTypes().FirstOrDefault(t => t.Name == newName);
                if (existing == null) return;
                typeId = existing.Id;
            }
            LoadResourceTypes();
            cmbType.SelectedValue = typeId;
        }

        var encryptedValue = DpapiEncryption.Encrypt(txtValue.Text);

        if (_editingEntryId.HasValue)
        {
            var entry = new Entry
            {
                Id = _editingEntryId.Value,
                EntryKey = txtKey.Text.Trim(),
                Value = encryptedValue,
                ResourceTypeId = typeId,
                Notes = string.IsNullOrWhiteSpace(txtNotes.Text) ? null : txtNotes.Text.Trim()
            };
            DatabaseHelper.UpdateEntry(entry);
            DatabaseHelper.SetEntryProjects(entry.Id, _selectedProjectIds);
        }
        else
        {
            var entry = new Entry
            {
                EntryKey = txtKey.Text.Trim(),
                Value = encryptedValue,
                ResourceTypeId = typeId,
                Notes = string.IsNullOrWhiteSpace(txtNotes.Text) ? null : txtNotes.Text.Trim()
            };
            int id = DatabaseHelper.InsertEntry(entry);
            DatabaseHelper.SetEntryProjects(id, _selectedProjectIds);
        }

        DialogResult = DialogResult.OK;
        Close();
    }

    private void btnCancel_Click(object? sender, EventArgs? e)
    {
        DialogResult = DialogResult.Cancel;
        Close();
    }
}
```

File `TestTap/TestTap/Forms/EntryForm.Designer.cs`:
```csharp
namespace TestTap.Forms;

partial class EntryForm
{
    private System.ComponentModel.IContainer? components = null;
    private ComboBox cmbType = null!;
    private TextBox txtKey = null!;
    private TextBox txtValue = null!;
    private TextBox txtNotes = null!;
    private CheckBox chkShowPassword = null!;
    private FlowLayoutPanel flpProjects = null!;
    private Button btnSave = null!;
    private Button btnCancel = null!;

    protected override void Dispose(bool disposing)
    {
        if (disposing && components != null) components.Dispose();
        base.Dispose(disposing);
    }

    private void InitializeComponent()
    {
        SuspendLayout();

        lblType = new Label { Text = "资源类型：", Location = new Point(15, 15), Size = new Size(80, 24) };
        cmbType.Location = new Point(100, 13);
        cmbType.Size = new Size(250, 24);
        cmbType.AutoCompleteMode = AutoCompleteMode.SuggestAppend;
        cmbType.AutoCompleteSource = AutoCompleteSource.ListItems;

        lblKey = new Label { Text = "标识名：", Location = new Point(15, 50), Size = new Size(80, 24) };
        txtKey.Location = new Point(100, 48);
        txtKey.Size = new Size(250, 24);

        lblValue = new Label { Text = "内容：", Location = new Point(15, 85), Size = new Size(80, 24) };
        txtValue.Location = new Point(100, 83);
        txtValue.Size = new Size(200, 24);
        txtValue.PasswordChar = '*';

        chkShowPassword.Text = "👁";
        chkShowPassword.Location = new Point(305, 83);
        chkShowPassword.Size = new Size(30, 24);
        chkShowPassword.CheckedChanged += chkShowPassword_CheckedChanged;

        lblProjects = new Label { Text = "关联项目：", Location = new Point(15, 120), Size = new Size(80, 24) };
        flpProjects.Location = new Point(100, 118);
        flpProjects.Size = new Size(250, 80);
        flpProjects.FlowDirection = FlowDirection.TopDown;

        lblNotes = new Label { Text = "备注：", Location = new Point(15, 210), Size = new Size(80, 24) };
        txtNotes.Location = new Point(100, 208);
        txtNotes.Size = new Size(250, 24);

        btnSave.Text = "保存";
        btnSave.Location = new Point(100, 245);
        btnSave.Size = new Size(80, 30);
        btnSave.Click += btnSave_Click;

        btnCancel.Text = "取消";
        btnCancel.Location = new Point(200, 245);
        btnCancel.Size = new Size(80, 30);
        btnCancel.Click += btnCancel_Click;

        AutoScaleMode = AutoScaleMode.Font;
        ClientSize = new Size(380, 290);
        FormBorderStyle = FormBorderStyle.FixedSingle;
        MaximizeBox = false;
        MinimizeBox = false;
        StartPosition = FormStartPosition.CenterParent;
        Text = "新增条目";
        Controls.AddRange(new Control[] {
            lblType, cmbType, lblKey, txtKey,
            lblValue, txtValue, chkShowPassword,
            lblProjects, flpProjects, lblNotes, txtNotes,
            btnSave, btnCancel
        });
        ResumeLayout(false);
        PerformLayout();
    }

    private Label lblType = null!;
    private Label lblKey = null!;
    private Label lblValue = null!;
    private Label lblProjects = null!;
    private Label lblNotes = null!;
}
```

- [ ] **Step 2: Build to verify**

```bash
dotnet build TestTap/TestTap.csproj
```
Expected: Build succeeds.

- [ ] **Step 3: Commit**

```bash
git add TestTap/TestTap/Forms/EntryForm.cs TestTap/TestTap/Forms/EntryForm.Designer.cs
git commit -m "feat: add entry add/edit form with project association"
```

---

### Task 10: ManageTypesForm + ChangePasswordForm

**Files:**
- Create: `TestTap/TestTap/Forms/ManageTypesForm.cs`
- Create: `TestTap/TestTap/Forms/ManageTypesForm.Designer.cs`
- Create: `TestTap/TestTap/Forms/ChangePasswordForm.cs`
- Create: `TestTap/TestTap/Forms/ChangePasswordForm.Designer.cs`

- [ ] **Step 1: Create ManageTypesForm**

File `TestTap/TestTap/Forms/ManageTypesForm.cs`:
```csharp
namespace TestTap.Forms;

public partial class ManageTypesForm : Form
{
    public ManageTypesForm()
    {
        InitializeComponent();
        RefreshList();
    }

    private void RefreshList()
    {
        lstTypes.Items.Clear();
        foreach (var rt in DatabaseHelper.GetAllResourceTypes())
            lstTypes.Items.Add(rt);
        lstTypes.DisplayMember = "Name";
    }

    private void btnAddType_Click(object? sender, EventArgs? e)
    {
        var name = txtNewType.Text.Trim();
        if (string.IsNullOrEmpty(name)) return;
        try
        {
            DatabaseHelper.InsertResourceType(name);
            txtNewType.Clear();
            RefreshList();
        }
        catch (Exception ex)
        {
            MessageBox.Show($"添加失败：{ex.Message}", "错误", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }

    private void btnDeleteType_Click(object? sender, EventArgs? e)
    {
        if (lstTypes.SelectedItem is not ResourceType rt) return;
        if (MessageBox.Show($"删除类型「{rt.Name}」将同时删除该类型下的所有条目，确定吗？",
            "确认删除", MessageBoxButtons.YesNo, MessageBoxIcon.Warning) != DialogResult.Yes)
            return;

        DatabaseHelper.DeleteResourceType(rt.Id);
        RefreshList();
    }
}
```

File `TestTap/TestTap/Forms/ManageTypesForm.Designer.cs`:
```csharp
namespace TestTap.Forms;

partial class ManageTypesForm
{
    private System.ComponentModel.IContainer? components = null;
    private ListBox lstTypes = null!;
    private TextBox txtNewType = null!;
    private Button btnAddType = null!;
    private Button btnDeleteType = null!;

    protected override void Dispose(bool disposing)
    {
        if (disposing && components != null) components.Dispose();
        base.Dispose(disposing);
    }

    private void InitializeComponent()
    {
        SuspendLayout();

        txtNewType.Location = new Point(15, 15);
        txtNewType.Size = new Size(200, 24);

        btnAddType.Text = "添加";
        btnAddType.Location = new Point(220, 13);
        btnAddType.Size = new Size(60, 28);
        btnAddType.Click += btnAddType_Click;

        lstTypes.Location = new Point(15, 50);
        lstTypes.Size = new Size(260, 160);

        btnDeleteType.Text = "删除选中类型";
        btnDeleteType.Location = new Point(15, 220);
        btnDeleteType.Size = new Size(120, 28);
        btnDeleteType.Click += btnDeleteType_Click;

        AutoScaleMode = AutoScaleMode.Font;
        ClientSize = new Size(300, 260);
        FormBorderStyle = FormBorderStyle.FixedSingle;
        MaximizeBox = false;
        MinimizeBox = false;
        StartPosition = FormStartPosition.CenterParent;
        Text = "管理资源类型";
        Controls.AddRange(new Control[] { txtNewType, btnAddType, lstTypes, btnDeleteType });
        ResumeLayout(false);
        PerformLayout();
    }
}
```

- [ ] **Step 2: Create ChangePasswordForm**

File `TestTap/TestTap/Forms/ChangePasswordForm.cs`:
```csharp
namespace TestTap.Forms;

public partial class ChangePasswordForm : Form
{
    public ChangePasswordForm()
    {
        InitializeComponent();
    }

    private void btnOK_Click(object? sender, EventArgs? e)
    {
        var storedHash = DatabaseHelper.GetSetting("password_hash");
        var storedSalt = DatabaseHelper.GetSetting("password_salt");
        if (storedHash == null || storedSalt == null) return;

        if (!PasswordHasher.VerifyPassword(txtOldPassword.Text, storedHash, storedSalt))
        {
            MessageBox.Show("旧密码不正确。", "验证失败", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            return;
        }

        var newPw = txtNewPassword.Text;
        if (newPw.Length < 6)
        {
            MessageBox.Show("密码长度至少6位。", "密码太弱", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            return;
        }
        if (newPw != txtConfirmPassword.Text)
        {
            MessageBox.Show("两次密码输入不一致。", "密码不匹配", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            return;
        }

        var (hash, salt) = PasswordHasher.CreateHash(newPw);
        DatabaseHelper.SetSetting("password_hash", hash);
        DatabaseHelper.SetSetting("password_salt", salt);
        MessageBox.Show("密码已更新。", "成功", MessageBoxButtons.OK, MessageBoxIcon.Information);
        DialogResult = DialogResult.OK;
        Close();
    }

    private void btnCancel_Click(object? sender, EventArgs? e)
    {
        DialogResult = DialogResult.Cancel;
        Close();
    }
}
```

File `TestTap/TestTap/Forms/ChangePasswordForm.Designer.cs`:
```csharp
namespace TestTap.Forms;

partial class ChangePasswordForm
{
    private System.ComponentModel.IContainer? components = null;
    private TextBox txtOldPassword = null!;
    private TextBox txtNewPassword = null!;
    private TextBox txtConfirmPassword = null!;
    private Button btnOK = null!;
    private Button btnCancel = null!;

    protected override void Dispose(bool disposing)
    {
        if (disposing && components != null) components.Dispose();
        base.Dispose(disposing);
    }

    private void InitializeComponent()
    {
        SuspendLayout();

        var lblOld = new Label { Text = "旧密码：", Location = new Point(20, 20), Size = new Size(80, 24) };
        txtOldPassword.PasswordChar = '*';
        txtOldPassword.Location = new Point(110, 18);
        txtOldPassword.Size = new Size(220, 24);

        var lblNew = new Label { Text = "新密码：", Location = new Point(20, 55), Size = new Size(80, 24) };
        txtNewPassword.PasswordChar = '*';
        txtNewPassword.Location = new Point(110, 53);
        txtNewPassword.Size = new Size(220, 24);

        var lblConfirm = new Label { Text = "确认新密码：", Location = new Point(20, 90), Size = new Size(80, 24) };
        txtConfirmPassword.PasswordChar = '*';
        txtConfirmPassword.Location = new Point(110, 88);
        txtConfirmPassword.Size = new Size(220, 24);

        btnOK.Text = "确定";
        btnOK.Location = new Point(80, 125);
        btnOK.Size = new Size(80, 30);
        btnOK.Click += btnOK_Click;

        btnCancel.Text = "取消";
        btnCancel.Location = new Point(200, 125);
        btnCancel.Size = new Size(80, 30);
        btnCancel.Click += btnCancel_Click;

        AutoScaleMode = AutoScaleMode.Font;
        ClientSize = new Size(360, 170);
        FormBorderStyle = FormBorderStyle.FixedSingle;
        MaximizeBox = false;
        MinimizeBox = false;
        StartPosition = FormStartPosition.CenterParent;
        Text = "修改密码";
        Controls.AddRange(new Control[] { lblOld, txtOldPassword, lblNew, txtNewPassword,
            lblConfirm, txtConfirmPassword, btnOK, btnCancel });
        ResumeLayout(false);
        PerformLayout();
    }
}
```

- [ ] **Step 3: Build to verify**

```bash
dotnet build TestTap/TestTap.csproj
```
Expected: Build succeeds.

- [ ] **Step 4: Commit**

```bash
git add TestTap/TestTap/Forms/ManageTypesForm.cs TestTap/TestTap/Forms/ManageTypesForm.Designer.cs
git add TestTap/TestTap/Forms/ChangePasswordForm.cs TestTap/TestTap/Forms/ChangePasswordForm.Designer.cs
git commit -m "feat: add resource type management and change password forms"
```

---

### Task 11: HotkeyManager + AutoLockManager

**Files:**
- Create: `TestTap/TestTap/Helpers/HotkeyManager.cs`
- Create: `TestTap/TestTap/Helpers/AutoLockManager.cs`

- [ ] **Step 1: Create HotkeyManager**

File `TestTap/TestTap/Helpers/HotkeyManager.cs`:
```csharp
using System.Runtime.InteropServices;

namespace TestTap.Helpers;

public static class HotkeyManager
{
    [DllImport("user32.dll")]
    private static extern bool RegisterHotKey(IntPtr hWnd, int id, uint fsModifiers, uint vk);

    [DllImport("user32.dll")]
    private static extern bool UnregisterHotKey(IntPtr hWnd, int id);

    public const int WM_HOTKEY = 0x0312;
    public const int HOTKEY_ID = 1;

    public enum Modifiers : uint
    {
        None = 0,
        Alt = 1,
        Control = 2,
        Shift = 4,
        Windows = 8
    }

    public static bool Register(IntPtr handle, string modifiers, string key)
    {
        uint mod = ParseModifiers(modifiers);
        uint vk = (uint)KeysExtensions.Parse(key);
        return RegisterHotKey(handle, HOTKEY_ID, mod, vk);
    }

    public static bool Unregister(IntPtr handle)
    {
        return UnregisterHotKey(handle, HOTKEY_ID);
    }

    private static uint ParseModifiers(string modifiers)
    {
        uint result = 0;
        foreach (var part in modifiers.Split('|'))
        {
            result |= part.Trim().ToLower() switch
            {
                "control" => (uint)Modifiers.Control,
                "shift" => (uint)Modifiers.Shift,
                "alt" => (uint)Modifiers.Alt,
                "windows" => (uint)Modifiers.Windows,
                _ => 0
            };
        }
        return result;
    }
}

internal static class KeysExtensions
{
    public static Keys Parse(string key)
    {
        return key.ToUpper() switch
        {
            "A" => Keys.A, "B" => Keys.B, "C" => Keys.C, "D" => Keys.D,
            "E" => Keys.E, "F" => Keys.F, "G" => Keys.G, "H" => Keys.H,
            "I" => Keys.I, "J" => Keys.J, "K" => Keys.K, "L" => Keys.L,
            "M" => Keys.M, "N" => Keys.N, "O" => Keys.O, "P" => Keys.P,
            "Q" => Keys.Q, "R" => Keys.R, "S" => Keys.S, "T" => Keys.T,
            "U" => Keys.U, "V" => Keys.V, "W" => Keys.W, "X" => Keys.X,
            "Y" => Keys.Y, "Z" => Keys.Z,
            "F1" => Keys.F1, "F2" => Keys.F2, "F3" => Keys.F3, "F4" => Keys.F4,
            "F5" => Keys.F5, "F6" => Keys.F6, "F7" => Keys.F7, "F8" => Keys.F8,
            "F9" => Keys.F9, "F10" => Keys.F10, "F11" => Keys.F11, "F12" => Keys.F12,
            _ => Keys.T
        };
    }
}
```

- [ ] **Step 2: Create AutoLockManager**

File `TestTap/TestTap/Helpers/AutoLockManager.cs`:
```csharp
namespace TestTap.Helpers;

public static class AutoLockManager
{
    private static Timer? _timer;
    private static bool _isLocked;
    private static DateTime _lastActivity = DateTime.Now;
    private static int _timeoutMinutes = 15;
    private static Action? _onLock;
    private static Action? _onUnlock;

    public static void Initialize(Action onLock, Action onUnlock, int timeoutMinutes)
    {
        _onLock = onLock;
        _onUnlock = onUnlock;
        _timeoutMinutes = timeoutMinutes;
    }

    public static void StartMonitoring(Control form)
    {
        form.MouseMove += (s, e) => RecordActivity();
        form.KeyPress += (s, e) => RecordActivity();
        Control? child = form;
        while (child != null)
        {
            child.MouseClick += (s, e) => RecordActivity();
            child = form.GetNextControl(child, true);
        }

        _timer = new Timer { Interval = 1000 };
        _timer.Tick += (s, e) => CheckAndLock();
        _timer.Start();
    }

    public static void StopMonitoring()
    {
        _timer?.Stop();
        _timer?.Dispose();
        _timer = null;
    }

    public static bool IsLocked() => _isLocked;

    public static void Lock()
    {
        if (_isLocked) return;
        _isLocked = true;
        _onLock?.Invoke();
    }

    public static void Unlock()
    {
        if (!_isLocked) return;
        _isLocked = false;
        RecordActivity();
        _onUnlock?.Invoke();
    }

    public static void RecordActivity()
    {
        if (!_isLocked) _lastActivity = DateTime.Now;
    }

    private static void CheckAndLock()
    {
        if (_isLocked || _timeoutMinutes <= 0) return;
        if ((DateTime.Now - _lastActivity).TotalMinutes >= _timeoutMinutes)
            Lock();
    }
}
```

- [ ] **Step 3: Build to verify**

```bash
dotnet build TestTap/TestTap.csproj
```
Expected: Build succeeds.

- [ ] **Step 4: Commit**

```bash
git add TestTap/TestTap/Helpers/HotkeyManager.cs TestTap/TestTap/Helpers/AutoLockManager.cs
git commit -m "feat: add global hotkey and auto-lock managers"
```

---

### Task 12: Program.cs (Entry Point with Startup Flow)

**Files:**
- Create: `TestTap/TestTap/Program.cs`
- Modify: `TestTap/TestTap/Forms/MainForm.cs` (add hotkey WndProc)

- [ ] **Step 1: Create Program.cs**

File `TestTap/TestTap/Program.cs`:
```csharp
using TestTap.Forms;

namespace TestTap;

internal static class Program
{
    private static readonly string AppDataPath =
        Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "TestTap");

    private static readonly string DbPath =
        Path.Combine(AppDataPath, "data.db");

    private static readonly string ConfigPath =
        Path.Combine(AppDataPath, "config.json");

    private static MainForm? _mainForm;
    private static NotifyIcon? _trayIcon;
    private static Config? _config;

    [STAThread]
    static void Main()
    {
        // Single instance check
        using var mutex = new Mutex(true, "TestTapSingleInstance", out bool createdNew);
        if (!createdNew)
        {
            MessageBox.Show("TestTap 已在运行。", "提示", MessageBoxButtons.OK, MessageBoxIcon.Information);
            return;
        }

        ApplicationConfiguration.Initialize();

        // Initialize database
        Directory.CreateDirectory(AppDataPath);
        DatabaseHelper.Initialize(DbPath);

        // Load config
        _config = ConfigManager.Load(ConfigPath);

        // Password check
        var hash = DatabaseHelper.GetSetting("password_hash");
        if (hash == null)
        {
            // First time setup
            using var setup = new SetupForm();
            if (setup.ShowDialog() != DialogResult.OK)
                return;
        }
        else
        {
            // Verify password
            // Check if locked
            var lockUntilStr = DatabaseHelper.GetSetting("lock_until");
            if (lockUntilStr != null && DateTime.TryParse(lockUntilStr, out var lockUntil) && lockUntil > DateTime.Now)
            {
                MessageBox.Show("尝试次数过多，程序已锁定3分钟。", "已锁定", MessageBoxButtons.OK, MessageBoxIcon.Warning);
                return;
            }

            using var auth = new AuthForm();
            if (auth.ShowDialog() != DialogResult.OK)
                return;
        }

        // Create tray icon
        _trayIcon = new NotifyIcon
        {
            Icon = SystemIcons.Application,
            Text = "TestTap",
            Visible = true,
            ContextMenuStrip = new ContextMenuStrip()
        };
        _trayIcon.ContextMenuStrip.Items.Add("显示主窗口", null, (s, e) => ShowMainForm());
        _trayIcon.ContextMenuStrip.Items.Add("锁定", null, (s, e) => LockNow());
        _trayIcon.ContextMenuStrip.Items.Add("-");
        _trayIcon.ContextMenuStrip.Items.Add("退出", null, (s, e) => ExitApp());
        _trayIcon.DoubleClick += (s, e) => ShowMainForm();

        // Create main form (initially hidden)
        _mainForm = new MainForm();
        _mainForm.Initialize(_config);
        _mainForm.FormClosed += (s, e) =>
        {
            AutoLockManager.StopMonitoring();
            HotkeyManager.Unregister(_mainForm.Handle);
            _trayIcon?.Dispose();
        };

        // Register global hotkey
        if (!HotkeyManager.Register(_mainForm.Handle, _config.HotkeyModifiers, _config.HotkeyKey))
        {
            MessageBox.Show("快捷键注册失败，请检查是否与其他程序冲突。\n可在配置文件中修改快捷键。",
                "热键冲突", MessageBoxButtons.OK, MessageBoxIcon.Warning);
        }

        // Initialize auto-lock
        AutoLockManager.Initialize(
            onLock: () => _mainForm.Invoke(() =>
            {
                _mainForm.Hide();
                _trayIcon?.ShowBalloonTip(2000, "TestTap", "已自动锁定", ToolTipIcon.Info);
            }),
            onUnlock: () => _mainForm.Invoke(() => { }),
            _config.AutoLockTimeoutMinutes
        );

        if (!_config.StartMinimized)
            _mainForm.Show();

        Application.Run(_mainForm);
    }

    private static void ShowMainForm()
    {
        if (_mainForm == null) return;
        if (AutoLockManager.IsLocked())
        {
            using var auth = new AuthForm();
            if (auth.ShowDialog() == DialogResult.OK)
            {
                AutoLockManager.Unlock();
                _mainForm.ShowAndFocusSearch();
            }
        }
        else
        {
            _mainForm.ShowAndFocusSearch();
        }
    }

    private static void LockNow()
    {
        _mainForm?.Hide();
        AutoLockManager.Lock();
    }

    private static void ExitApp()
    {
        _trayIcon?.Visible = false;
        _trayIcon?.Dispose();
        Application.Exit();
    }
}
```

- [ ] **Step 2: Add WndProc override to MainForm for hotkey handling**

Add to `MainForm.cs`:
```csharp
protected override void WndProc(ref Message m)
{
    if (m.Msg == HotkeyManager.WM_HOTKEY && m.WParam.ToInt32() == HotkeyManager.HOTKEY_ID)
    {
        if (AutoLockManager.IsLocked())
        {
            using var auth = new AuthForm();
            if (auth.ShowDialog() == DialogResult.OK)
            {
                AutoLockManager.Unlock();
                ShowAndFocusSearch();
            }
        }
        else
        {
            if (Visible)
                Hide();
            else
                ShowAndFocusSearch();
        }
        return;
    }
    base.WndProc(ref m);
}
```

- [ ] **Step 3: Create tray icon resource**

Since we can't generate .ico files from code, create a simple placeholder:
```bash
# Use a built-in .NET icon as fallback
# The SystemIcons.Application will be used at runtime
```

- [ ] **Step 4: Build whole solution**

```bash
dotnet build
```
Expected: Build succeeds.

- [ ] **Step 5: Commit**

```bash
git add TestTap/TestTap/Program.cs
git commit -m "feat: add program entry with startup flow, tray, hotkey, auto-lock"
```

---

### Task 13: Integration Testing & Verification

**Files:**
- Modify: `TestTap/TestTap/Program.cs` (if needed)

- [ ] **Step 1: Full solution build**

```bash
dotnet build
dotnet test TestTap.Tests/TestTap.Tests.csproj
```
Expected: Build succeeds, all tests PASS.

- [ ] **Step 2: Publish NativeAOT single-file exe**

```bash
dotnet publish TestTap/TestTap.csproj -c Release -r win-x64 --self-contained true -p:PublishSingleFile=true -p:PublishTrimmed=true -o ./publish
```
Expected: `publish/TestTap.exe` is created (~8-12 MB).

- [ ] **Step 3: Manual smoke test checklist**

Verify these flows by running `publish/TestTap.exe`:

- [ ] First launch → SetupForm appears
- [ ] Set password and confirm → enters main window (or tray if start_minimized)
- [ ] `Ctrl+Shift+T` → window shows/hides
- [ ] Add a project → appears in left list
- [ ] Select project, add entry → appears in right panel
- [ ] Right-click entry → Copy/Edit/Delete menu
- [ ] Double-click URL-type entry → browser opens
- [ ] Close window (X) → hides to tray
- [ ] Right-click tray → Lock, Show, Exit
- [ ] Lock from tray → next hotkey press requires password
- [ ] Wait 15 min idle → auto-locks (or use Lock menu item)
- [ ] Wrong password 5 times → locked out for 3 minutes
- [ ] Re-launch while running → shows "已在运行"

- [ ] **Step 4: Final commit**

```bash
git add -A
git commit -m "chore: integration, build verification, and smoke test"
```

---

## Build Environment Notes (Added 2026-05-18)

### NuGet / Test Project

- **Test project removed:** `TestTap.Tests` was removed from the solution because `nuget.org` is unreachable from this offline build environment. The test project required `xunit`, `xunit.runner.visualstudio`, and `Microsoft.NET.Test.Sdk` packages which could not be restored.
- **Local NuGet cache:** All available NuGet packages are cached locally at `C:\Users\DevCenter\local-nuget` and consumed via `nuget.config` at `TestTap\nuget.config`.
- **Tests skipped:** Unit tests specified in the original plan (Tasks 2–6: ModelsTests, PasswordHasherTests, DpapiEncryptionTests, DatabaseHelperTests, ConfigManagerTests) were skipped due to the offline NuGet constraint.
- **Re-enabling tests:** To restore test support, ensure `nuget.org` is reachable, then re-add `TestTap.Tests\TestTap.Tests.csproj` to the solution with:
  ```bash
  dotnet sln add TestTap.Tests/TestTap.Tests.csproj
  dotnet test TestTap.Tests/TestTap.Tests.csproj
  ```

### Stale Stub Files Cleanup

- Removed stale stub files `TestTap/Forms/AutoLockManager.cs` and `TestTap/Forms/HotkeyManager.cs` during final integration. These were placeholder stubs created before the real implementations in `TestTap/Helpers/` were written. Their removal does not affect the build.
