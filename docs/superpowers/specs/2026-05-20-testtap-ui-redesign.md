# TestTap UI Redesign: Slim Panel Approach

**Date:** 2026-05-20
**Status:** Design Approved
**Framework:** .NET 8 WinForms (native AOT)

## Problem Statement

TestTap's functionality is complete but the UI is hard to use. The primary workflow — hotkey → search → click to copy credential — is buried under excessive chrome: a 200px sidebar for project navigation, a modal dialog for entry creation/editing, and a rigid ListView with poor information density.

## Design Principles

1. **Search-first** — The app's primary use case is finding and copying credentials. Searching should be the default state, not a mode.
2. **No modal interruption** — Modal dialogs block the user's context. All CRUD operations happen inline.
3. **Information density** — Cards show type icon, entry key, masked value, and project tags at a glance.
4. **Keyboard-friendly** — Every common action reachable via keyboard shortcut.
5. **Zero new dependencies** — Must remain a single NativeAOT exe under 10MB with no runtime dependencies.

## 1. Overall Layout

```
┌──────────────────────────────────────────────────┐
│  Title bar                           [—] [□] [×] │
├──────────────────────────────────────────────────┤
│  🔍 Search...   [All Projects ▾] [All Types ▾]   │  ← Toolbar (fixed)
├──────────────────────────────────────────────────┤
│                                                    │
│  ▸ Accounts (3)                                   │  ← Group heading
│  ┌──────────────────────────────────────────────┐ │
│  │ [👤] admin-test                ●●●●●●       │ │  ← Entry card
│  │      ProjectA · ProjectB                      │ │  ← Project tags
│  └──────────────────────────────────────────────┘ │
│  ┌──────────────────────────────────────────────┐ │
│  │ [👤] dev-user                 ●●●●●●        │ │
│  │      ProjectA                                 │ │
│  └──────────────────────────────────────────────┘ │
│                                                    │
│  ▾ URLs (2)                                       │  ← Collapsed group
│  ▾ Configs (1)                                    │
│                                                    │
├──────────────────────────────────────────────────┤
│  [+ New]  [Manage Types]          6 entries       │  ← Status bar
└──────────────────────────────────────────────────┘
```

- **No sidebar.** The left project panel is removed entirely. Projects become a filter dropdown.
- **Window size:** Default 500×550, minimum 380×400 (down from 700×500).
- **Border:** `Sizable` (resizable), but defaults to this compact size for quick-hotkey use.

## 2. Toolbar

| Element | Behavior |
|---------|----------|
| Search box | Default 220px wide, expands to 320px on focus. Debounced at 300ms.
| Project filter | ComboBox: "All Projects" + project list. Filters entries + scopes search. |
| Type filter | ComboBox: "All Types" + resource type list. Quick filter. |
| Lock button | Locks the app (requires re-auth). |
| Ctrl+F or / | Focus search, select all text. |
| Esc | Clear search (if text) / hide window (if empty). |

## 3. Entry Card Design

```
┌──────────────────────────────────────────┐
│ [👤] admin-test              ●●●●●●      │
│      ProjectA · ProjectB                  │
└──────────────────────────────────────────┘
```

- **Background:** White, 6px radius, `1px solid #E8E8E8`.
- **Hover:** `1px solid #D0D0D0`, subtle shadow.
- **Type icon** (left margin):
  - 👤 Account
  - 🔗 URL (blue left border `3px solid #4A90D9`)
  - ⚙ Config (green left border `3px solid #34A853`)
  - 🔑 Key
  - 📝 Other
- **Sensitive masking:** Non-URL/non-Config types display `●` characters (gray, monospace, max 12 chars).
- **Project tags:** Small pills below the key, only shown when viewing "All Projects" or when an entry belongs to multiple projects.
- **Gap between cards:** 4px.

### Interaction Rules

| Action | Behavior |
|--------|----------|
| Left click on key | Copy key to clipboard, flash status bar (green text, 1.5s) |
| Left click on value | Copy decrypted value to clipboard, flash preview |
| Double click | If type=URL, open in default browser. Otherwise, copy value. |
| Right click | ContextMenu: Edit / Delete / Copy Key / Copy Value |
| Hover | Highlight border + shadow |

## 4. Grouping & Collapsing

Entries are grouped by resource type, ordered alphabetically. Each group heading:

`▸ Accounts (3)` — click toggles collapse/expand.

- Default: all groups expanded.
- Collapsed state persists for the session (toggle state in memory, not config).
- Group count reflects filtered (not total) entries.

## 5. Inline Add/Edit Panel

Replace the modal `EntryForm` with an inline panel that appears below the toolbar (show/hide, no animation).

### Layout

```
┌──────────────────────────────────────────────┐
│  ✕ Close     New Entry                       │
├──────────────────────────────────────────────┤
│  Type:     [Account           ▾] [+ New Type] │
│  Key:      [______________________]           │
│  Value:    [______________________] [👁 Show] │
│  Projects: ☑ ProjectA  ☑ ProjectB  ☐ Common  │
│  Notes:    [______________________]           │
│                                              │
│           [Cancel]  [💾 Save]                │
└──────────────────────────────────────────────┘
```

### Behavior

| Element | Behavior |
|---------|----------|
| "+ New" button | Panel slides down from toolbar, dims list underneath. |
| Edit (from right-click menu) | Panel slides down, pre-filled with entry data. |
| ✕ / Cancel | Panel slides up, reveals entries. No unsaved data lost (show confirmation if dirty). |
| Ctrl+Enter | Save (same as clicking Save). |
| Type dropdown | `DropDown` style with `AutoComplete`. Typing a new name auto-creates the type on save. |
| "+ New Type" link | Opens ManageTypesForm as a lightweight dialog (non-modal). |
| Value "Show" toggle | Toggles `PasswordChar` between `*` and `\0`. |
| Project checkboxes | All projects shown. Default checked: current project (if one is selected in filter). |
| Validation | Key and Value required. If empty, highlight field border red, show message in status bar (no `MessageBox`). |
| Save | Encrypts via DPAPI, writes to DB, collapses panel, refreshes list. |
| Error | Display error in status bar (red text, 3s); panel stays open. |

### What replaces EntryForm

The existing `EntryForm` (modal dialog, 380×280 fixed size) is deleted. Its logic is moved into a `Panel` control added to the main form.

## 6. Visual Style

| Token | Value |
|-------|-------|
| Font | Segoe UI 9pt (unchanged) |
| Background | `#FAFAFA` |
| Toolbar bg | `#F0F0F0` |
| Card bg | `#FFFFFF` |
| Card border | `#E8E8E8` |
| Card hover | `#D0D0D0` border, `rgba(0,0,0,0.04)` shadow |
| URL border | `3px solid #4A90D9` |
| Config border | `3px solid #34A853` |
| Group heading | `#333333`, weight 600 |
| Status bar | `#F5F5F5`, `BorderStyle.None` |
| Primary button | `BackColor=#4A90D9`, `ForeColor=White` |
| Default button | `BackColor=#E6E6E6`, `FlatStyle.Flat` |
| Divider | `1px solid #E5E5E5` |
| Spacing | 8px base grid |

## 7. Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| Ctrl+Shift+T | Global hotkey: show/hide window |
| Ctrl+F or / | Focus search box |
| Ctrl+N | Open inline add panel |
| Esc | Clear search / hide window |
| Ctrl+Enter | Save inline edit |
| ↑ / ↓ | Navigate search results |
| Enter | Copy selected entry value |

## 8. Other Forms

- **AuthForm** — Keep as-is (password entry for locked state). Minor style alignment (button colors, spacing).
- **SetupForm** — Keep as-is (first-time password setup). Minor style update.
- **ChangePasswordForm** — Keep as-is. Minor style update.
- **ManageTypesForm** — Keep as a lightweight dialog (non-modal; can be opened while editing). Buttons realigned to match new style.

No functional changes to these forms. Only visual alignment.

## 9. Implementation Boundary

This redesign changes **only the UI layer** of TestTap. The following remain completely unchanged:
- Data layer (`DatabaseHelper`, `Models`, SQLite schema)
- Security layer (`PasswordHasher`, `DpapiEncryption`)
- Configuration (`ConfigManager`, `config.json` format)
- System tray / NotifyIcon behavior
- Global hotkey registration
- Auto-lock timer
- Single-instance mutex
- All existing tests

## Files to Change

| File | Change |
|------|--------|
| `Forms/MainForm.cs` | Rewrite: remove EntryForm references, add inline panel logic |
| `Forms/MainForm.Designer.cs` | Rewrite: new layout with cards toolbar inline panel |
| `Forms/EntryForm.cs` | Delete (logic inlined into MainForm) |
| `Forms/EntryForm.Designer.cs` | Delete |
| `Forms/ManageTypesForm.Designer.cs` | Minor style alignment |
| `Forms/AuthForm.Designer.cs` | Minor style alignment |
| `Forms/SetupForm.Designer.cs` | Minor style alignment |
| `Forms/ChangePasswordForm.Designer.cs` | Minor style alignment |
| `Program.cs` | Possibly remove EntryForm reference |

## Files to Delete

- `Forms/EntryForm.cs`
- `Forms/EntryForm.Designer.cs`
