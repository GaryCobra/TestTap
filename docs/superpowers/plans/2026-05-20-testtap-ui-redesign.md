# TestTap UI Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Redesign TestTap's UI from a sidebar+ListView+modal layout to a single-panel, search-first, card-based design with inline editing.

**Architecture:** Remove the left project panel and modal EntryForm. Replace with a toolbar (search + filter dropdowns), a FlowLayoutPanel of custom EntryCard UserControls grouped by resource type, and an inline EntryEditPanel that shows/hides below the toolbar. All data/security layers remain untouched.

**Tech Stack:** .NET 8 WinForms, NativeAOT, single exe.

---

### Task 1: Create EntryCard UserControl

**Files:**
- Create: `TestTap/Forms/EntryCard.cs`
- Create: `TestTap/Forms/EntryCard.Designer.cs`

This UserControl represents a single credential entry as a visual card.

- [ ] **Step 1: Create EntryCard.Designer.cs**

```csharp
namespace TestTap.Forms;

partial class EntryCard
{
    private System.ComponentModel.IContainer? components = null;
    private Label lblIcon = null!;
    private Label lblKey = null!;
    private Label lblValue = null!;
    private FlowLayoutPanel flpProjects = null!;

    protected override void Dispose(bool disposing)
    {
        if (disposing && components != null) components.Dispose();
        base.Dispose(disposing);
    }

    private void InitializeComponent()
    {
        components = new System.ComponentModel.Container();
        lblIcon = new Label();
        lblKey = new Label();
        lblValue = new Label();
        flpProjects = new FlowLayoutPanel();
        SuspendLayout();

        lblIcon.Size = new Size(22, 22);
        lblIcon.Location = new Point(10, 10);
        lblIcon.TextAlign = ContentAlignment.MiddleCenter;
        lblIcon.Font = new Font("Segoe UI", 11f);

        lblKey.AutoSize = true;
        lblKey.Location = new Point(38, 8);
        lblKey.Font = new Font("Segoe UI", 9f, FontStyle.Regular);
        lblKey.ForeColor = Color.FromArgb(34, 34, 34);

        lblValue.AutoSize = true;
        lblValue.Location = new Point(38, 26);
        lblValue.Font = new Font("Segoe UI", 8.5f);
        lblValue.ForeColor = Color.FromArgb(153, 153, 153);

        flpProjects.AutoSize = true;
        flpProjects.Location = new Point(38, 28);
        flpProjects.Height = 0;
        flpProjects.Margin = new Padding(0);

        Height = 44;
        Width = 280;
        BackColor = Color.White;
        Margin = new Padding(4, 2, 4, 2);
        Padding = new Padding(0);

        Controls.AddRange(new Control[] { lblIcon, lblKey, lblValue, flpProjects });

        ResumeLayout(false);
        PerformLayout();
    }
}
```

- [ ] **Step 2: Create EntryCard.cs**

```csharp
using TestTap.Data;

namespace TestTap.Forms;

public partial class EntryCard : UserControl
{
    public Entry? Entry { get; private set; }
    public string EntryKey { get; private set; } = "";
    public string DecryptedValue { get; private set; } = "";
    public string TypeName { get; private set; } = "";
    public List<string> ProjectNames { get; private set; } = new();
    public bool IsSensitive { get; private set; } = true;
    public bool IsUrl { get; private set; }
    public bool IsConfig { get; private set; }

    private bool _isHovered;
    private Color _borderColor = Color.FromArgb(232, 232, 232);
    private int _leftBorderWidth = 0;
    private Color _leftBorderColor = Color.Transparent;

    public event EventHandler<EntryClickEventArgs>? EntryClick;
    public event EventHandler<EntryClickEventArgs>? EntryDoubleClick;

    private static readonly Dictionary<string, string> TypeIcons = new()
    {
        ["账号"] = "\U0001F464",  // 👤
        ["地址"] = "\U0001F517",  // 🔗
        ["配置"] = "\u2699",      // ⚙
        ["密钥"] = "\U0001F511",  // 🔑
    };

    public EntryCard()
    {
        InitializeComponent();
        SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.UserPaint |
                 ControlStyles.DoubleBuffer | ControlStyles.ResizeRedraw, true);
    }

    public void LoadEntry(Entry entry, string decryptedValue, string typeName, List<string> projectNames)
    {
        Entry = entry;
        EntryKey = entry.EntryKey;
        DecryptedValue = decryptedValue;
        TypeName = typeName;
        ProjectNames = projectNames;

        var icon = TypeIcons.GetValueOrDefault(typeName, "\U0001F4DD"); // 📝
        lblIcon.Text = icon;

        lblKey.Text = entry.EntryKey;

        IsUrl = typeName == "地址";
        IsConfig = typeName == "配置";
        IsSensitive = !IsUrl && !IsConfig;

        if (IsSensitive)
        {
            lblValue.Text = new string('\u25CF', Math.Min(decryptedValue.Length, 12));
            lblValue.ForeColor = Color.FromArgb(153, 153, 153);
            lblValue.Font = new Font("Consolas", 9f);
        }
        else
        {
            lblValue.Text = decryptedValue;
            lblValue.ForeColor = IsUrl ? Color.FromArgb(74, 144, 217) : Color.FromArgb(85, 85, 85);
        }

        if (IsUrl)
        {
            _leftBorderWidth = 3;
            _leftBorderColor = Color.FromArgb(74, 144, 217);
        }
        else if (IsConfig)
        {
            _leftBorderWidth = 3;
            _leftBorderColor = Color.FromArgb(52, 168, 83);
            lblValue.Font = new Font("Consolas", 9f);
        }

        flpProjects.Controls.Clear();
        foreach (var pname in projectNames)
        {
            flpProjects.Controls.Add(new Label
            {
                Text = pname,
                AutoSize = true,
                Font = new Font("Segoe UI", 7.5f),
                ForeColor = Color.FromArgb(153, 153, 153),
                Margin = new Padding(0, 0, 6, 0)
            });
        }
        if (projectNames.Count > 0)
        {
            lblValue.Top = 10;
            flpProjects.Top = 26;
        }
        else
        {
            lblValue.Top = 14;
        }

        Invalidate();
    }

    protected override void OnPaint(PaintEventArgs e)
    {
        base.OnPaint(e);
        var g = e.Graphics;
        g.SmoothingMode = System.Drawing.Drawing2D.SmoothingMode.AntiAlias;

        using var path = new System.Drawing.Drawing2D.GraphicsPath();
        int r = 6;
        var rect = new Rectangle(0, 0, Width - 1, Height - 1);
        path.AddArc(rect.X, rect.Y, r, r, 180, 90);
        path.AddArc(rect.Right - r, rect.Y, r, r, 270, 90);
        path.AddArc(rect.Right - r, rect.Bottom - r, r, r, 0, 90);
        path.AddArc(rect.X, rect.Bottom - r, r, r, 90, 90);
        path.CloseFigure();

        using var bgBrush = new SolidBrush(BackColor);
        g.FillPath(bgBrush, path);

        using var pen = new Pen(_isHovered ? Color.FromArgb(208, 208, 208) : _borderColor);
        g.DrawPath(pen, path);

        if (_leftBorderWidth > 0)
        {
            using var leftPen = new Pen(_leftBorderColor, 3);
            g.DrawLine(leftPen, 3, 6, 3, Height - 6);
        }

        if (_isHovered)
        {
            using var shadowBrush = new SolidBrush(Color.FromArgb(10, 0, 0, 0));
            g.FillPath(shadowBrush, path);
        }
    }

    protected override void OnMouseEnter(EventArgs e)
    {
        base.OnMouseEnter(e);
        _isHovered = true;
        Invalidate();
    }

    protected override void OnMouseLeave(EventArgs e)
    {
        base.OnMouseLeave(e);
        _isHovered = false;
        Invalidate();
    }

    protected override void OnClick(EventArgs e)
    {
        base.OnClick(e);
        EntryClick?.Invoke(this, new EntryClickEventArgs(Entry, EntryKey, DecryptedValue));
    }

    protected override void OnDoubleClick(EventArgs e)
    {
        base.OnDoubleClick(e);
        EntryDoubleClick?.Invoke(this, new EntryClickEventArgs(Entry, EntryKey, DecryptedValue));
    }
}

public class EntryClickEventArgs : EventArgs
{
    public Entry? Entry { get; }
    public string Key { get; }
    public string Value { get; }
    public EntryClickEventArgs(Entry? entry, string key, string value)
    {
        Entry = entry; Key = key; Value = value;
    }
}
```

- [ ] **Step 3: Build to verify compilation**

Run: `dotnet build TestTap/TestTap.csproj`
Expected: Build succeeds with 0 errors.

---

### Task 2: Create Inline EntryEditPanel

**Files:**
- Create: `TestTap/Forms/EntryEditPanel.cs`

A Panel that appears below the toolbar for adding/editing entries without a modal dialog.

- [ ] **Step 1: Create EntryEditPanel.cs**

```csharp
using TestTap.Data;
using TestTap.Security;

namespace TestTap.Forms;

public partial class EntryEditPanel : Panel
{
    private int? _editingEntryId;
    private List<int> _selectedProjectIds = new();
    private FlowLayoutPanel flpProjectChecks = null!;

    // Controls
    private ComboBox cmbType = null!;
    private TextBox txtKey = null!;
    private TextBox txtValue = null!;
    private CheckBox chkShow = null!;
    private TextBox txtNotes = null!;
    private Button btnSave = null!;
    private Button btnCancel = null!;
    private Label lblTitle = null!;
    private LinkLabel lnkManageTypes = null!;
    private Panel contentPanel = null!;

    public event EventHandler? Saved;
    public event EventHandler? Cancelled;

    public EntryEditPanel()
    {
        InitializePanel();
    }

    private void InitializePanel()
    {
        Height = 0;
        Dock = DockStyle.Top;
        BackColor = Color.FromArgb(240, 240, 240);
        Padding = new Padding(0);

        contentPanel = new Panel
        {
            Height = 230,
            Dock = DockStyle.Top,
            BackColor = Color.FromArgb(250, 250, 250),
            Padding = new Padding(16, 8, 16, 8)
        };

        lblTitle = new Label
        {
            Text = "新增条目",
            Font = new Font("Segoe UI", 10f, FontStyle.Bold),
            Location = new Point(16, 8),
            Size = new Size(300, 22),
            ForeColor = Color.FromArgb(51, 51, 51)
        };
        contentPanel.Controls.Add(lblTitle);

        var closeBtn = new Label
        {
            Text = "\u2715",
            Cursor = Cursors.Hand,
            Location = new Point(Width - 40, 8),
            Size = new Size(24, 22),
            TextAlign = ContentAlignment.MiddleCenter,
            ForeColor = Color.FromArgb(153, 153, 153)
        };
        closeBtn.Click += (s, e) => HidePanel();
        contentPanel.Controls.Add(closeBtn);

        var y = 38;

        // Type
        var lblType = new Label { Text = "资源类型：", Location = new Point(16, y + 4), Size = new Size(80, 24) };
        cmbType = new ComboBox
        {
            Location = new Point(100, y), Size = new Size(180, 24),
            DropDownStyle = ComboBoxStyle.DropDown,
            AutoCompleteMode = AutoCompleteMode.SuggestAppend,
            AutoCompleteSource = AutoCompleteSource.ListItems
        };
        lnkManageTypes = new LinkLabel
        {
            Text = "+ 新建类型",
            Location = new Point(290, y + 3),
            AutoSize = true,
            LinkColor = Color.FromArgb(74, 144, 217)
        };
        lnkManageTypes.Click += (s, e) =>
        {
            using var form = new ManageTypesForm();
            form.ShowDialog();
            LoadTypes();
        };
        contentPanel.Controls.AddRange(new Control[] { lblType, cmbType, lnkManageTypes });

        y += 32;

        // Key
        var lblKey = new Label { Text = "标识名：", Location = new Point(16, y + 4), Size = new Size(80, 24) };
        txtKey = new TextBox { Location = new Point(100, y), Size = new Size(220, 24) };
        contentPanel.Controls.AddRange(new Control[] { lblKey, txtKey });

        y += 32;

        // Value
        var lblValue = new Label { Text = "内容：", Location = new Point(16, y + 4), Size = new Size(80, 24) };
        txtValue = new TextBox { Location = new Point(100, y), Size = new Size(180, 24), PasswordChar = '*' };
        chkShow = new CheckBox
        {
            Text = "显示", Location = new Point(286, y + 1),
            AutoSize = true, Checked = false
        };
        chkShow.CheckedChanged += (s, e) =>
            txtValue.PasswordChar = chkShow.Checked ? '\0' : '*';
        contentPanel.Controls.AddRange(new Control[] { lblValue, txtValue, chkShow });

        y += 32;

        // Projects
        var lblProjects = new Label { Text = "关联项目：", Location = new Point(16, y + 2), Size = new Size(80, 24) };
        flpProjectChecks = new FlowLayoutPanel
        {
            Location = new Point(100, y), Size = new Size(220, 50),
            FlowDirection = FlowDirection.TopDown,
            AutoScroll = true
        };
        contentPanel.Controls.AddRange(new Control[] { lblProjects, flpProjectChecks });

        y += 58;

        // Notes
        var lblNotes = new Label { Text = "备注：", Location = new Point(16, y + 4), Size = new Size(80, 24) };
        txtNotes = new TextBox { Location = new Point(100, y), Size = new Size(220, 24) };
        contentPanel.Controls.AddRange(new Control[] { lblNotes, txtNotes });

        y += 36;

        // Buttons
        btnCancel = new Button
        {
            Text = "取消", Location = new Point(160, y), Size = new Size(75, 28),
            FlatStyle = FlatStyle.Flat, BackColor = Color.FromArgb(230, 230, 230),
            FlatAppearance = { BorderSize = 0 }
        };
        btnCancel.Click += (s, e) => HidePanel();

        btnSave = new Button
        {
            Text = "保存", Location = new Point(245, y), Size = new Size(75, 28),
            FlatStyle = FlatStyle.Flat, BackColor = Color.FromArgb(74, 144, 217),
            ForeColor = Color.White, FlatAppearance = { BorderSize = 0 }
        };
        btnSave.Click += btnSave_Click;

        contentPanel.Controls.AddRange(new Control[] { btnCancel, btnSave });

        Controls.Add(contentPanel);
    }

    public void ShowForNew()
    {
        _editingEntryId = null;
        lblTitle.Text = "新增条目";
        ClearFields();
        LoadTypes();
        LoadProjects(null);
        ShowPanel();
    }

    public void ShowForEdit(Entry entry)
    {
        _editingEntryId = entry.Id;
        lblTitle.Text = "编辑条目";
        LoadTypes();
        cmbType.SelectedValue = entry.ResourceTypeId;
        txtKey.Text = entry.EntryKey;
        try { txtValue.Text = DpapiEncryption.Decrypt(entry.Value); }
        catch { txtValue.Text = entry.Value; }
        txtNotes.Text = entry.Notes;
        var pids = DatabaseHelper.GetProjectIdsForEntry(entry.Id);
        _selectedProjectIds = pids;
        LoadProjects(pids);
        ShowPanel();
    }

    private void ClearFields()
    {
        txtKey.Text = ""; txtValue.Text = ""; txtNotes.Text = "";
        txtValue.PasswordChar = '*'; chkShow.Checked = false;
        _selectedProjectIds = new List<int>();
    }

    private void LoadTypes()
    {
        cmbType.DataSource = null;
        var types = DatabaseHelper.GetAllResourceTypes();
        cmbType.DataSource = types;
        cmbType.DisplayMember = "Name";
        cmbType.ValueMember = "Id";
    }

    private void LoadProjects(List<int>? checkedIds)
    {
        flpProjectChecks.Controls.Clear();
        var projects = DatabaseHelper.GetAllProjects();
        foreach (var p in projects)
        {
            var cb = new CheckBox
            {
                Text = p.Name, Tag = p.Id, AutoSize = true,
                Checked = checkedIds?.Contains(p.Id) ?? false,
                FlatStyle = FlatStyle.Standard
            };
            cb.CheckedChanged += (s, e) => UpdateSelectedProjects();
            flpProjectChecks.Controls.Add(cb);
        }
    }

    private void UpdateSelectedProjects()
    {
        _selectedProjectIds = flpProjectChecks.Controls
            .OfType<CheckBox>().Where(cb => cb.Checked && cb.Tag is int)
            .Select(cb => (int)cb.Tag!).ToList();
    }

    private void ShowPanel()
    {
        Height = contentPanel.Height + 4;
        BringToFront();
    }

    private void HidePanel()
    {
        Height = 0;
        Cancelled?.Invoke(this, EventArgs.Empty);
    }

    private void btnSave_Click(object? sender, EventArgs? e)
    {
        if (string.IsNullOrWhiteSpace(txtKey.Text) || string.IsNullOrWhiteSpace(txtValue.Text))
        {
            (string.IsNullOrWhiteSpace(txtKey.Text) ? txtKey : txtValue).BackColor = Color.FromArgb(255, 230, 230);
            return;
        }

        int typeId;
        if (cmbType.SelectedValue is int existingId)
            typeId = existingId;
        else
        {
            var newName = cmbType.Text.Trim();
            if (string.IsNullOrEmpty(newName)) return;
            try { typeId = DatabaseHelper.InsertResourceType(newName); }
            catch
            {
                var t = DatabaseHelper.GetAllResourceTypes().FirstOrDefault(x => x.Name == newName);
                if (t == null) return;
                typeId = t.Id;
            }
            LoadTypes();
            cmbType.SelectedValue = typeId;
        }

        var encrypted = DpapiEncryption.Encrypt(txtValue.Text);

        if (_editingEntryId.HasValue)
        {
            var e2 = new Entry
            {
                Id = _editingEntryId.Value, EntryKey = txtKey.Text.Trim(),
                Value = encrypted, ResourceTypeId = typeId,
                Notes = string.IsNullOrWhiteSpace(txtNotes.Text) ? null : txtNotes.Text.Trim()
            };
            DatabaseHelper.UpdateEntry(e2);
            DatabaseHelper.SetEntryProjects(e2.Id, _selectedProjectIds);
        }
        else
        {
            var e2 = new Entry
            {
                EntryKey = txtKey.Text.Trim(), Value = encrypted,
                ResourceTypeId = typeId,
                Notes = string.IsNullOrWhiteSpace(txtNotes.Text) ? null : txtNotes.Text.Trim()
            };
            int id = DatabaseHelper.InsertEntry(e2);
            DatabaseHelper.SetEntryProjects(id, _selectedProjectIds);
        }

        HidePanel();
        Saved?.Invoke(this, EventArgs.Empty);
    }
}
```

- [ ] **Step 2: Build**

Run: `dotnet build TestTap/TestTap.csproj`
Expected: Build succeeds with 0 errors.

---

### Task 3: Rewrite MainForm Layout

**Files:**
- Modify: `TestTap/Forms/MainForm.cs` (full rewrite)
- Modify: `TestTap/Forms/MainForm.Designer.cs` (full rewrite)

This is the biggest change. The MainForm gets a completely new layout: toolbar, entry list area, inline edit panel, and status bar.

- [ ] **Step 1: Rewrite MainForm.Designer.cs**

```csharp
namespace TestTap.Forms;

partial class MainForm
{
    private System.ComponentModel.IContainer? components = null;
    private Panel toolStrip = null!;
    private TextBox txtSearch = null!;
    private ComboBox cmbProjectFilter = null!;
    private ComboBox cmbTypeFilter = null!;
    private Button btnAddEntry = null!;
    private Button btnLock = null!;
    private System.Windows.Forms.Timer searchTimer = null!;
    private FlowLayoutPanel flpEntries = null!;
    private Label lblStatus = null!;
    private EntryEditPanel editPanel = null!;
    private Label lblSearchIcon = null!;

    protected override void Dispose(bool disposing)
    {
        if (disposing && components != null) components.Dispose();
        base.Dispose(disposing);
    }

    private void InitializeComponent()
    {
        components = new System.ComponentModel.Container();
        toolStrip = new Panel();
        txtSearch = new TextBox();
        cmbProjectFilter = new ComboBox();
        cmbTypeFilter = new ComboBox();
        btnAddEntry = new Button();
        btnLock = new Button();
        searchTimer = new System.Windows.Forms.Timer(components);
        flpEntries = new FlowLayoutPanel();
        lblStatus = new Label();
        editPanel = new EntryEditPanel();
        toolStrip.SuspendLayout();
        SuspendLayout();

        // Toolstrip
        toolStrip.Dock = DockStyle.Top;
        toolStrip.Height = 40;
        toolStrip.BackColor = Color.FromArgb(240, 240, 240);
        toolStrip.Padding = new Padding(8, 6, 8, 6);

        txtSearch.Size = new Size(220, 28);
        txtSearch.Location = new Point(32, 6);
        txtSearch.BorderStyle = BorderStyle.FixedSingle;
        txtSearch.Font = new Font("Segoe UI", 9f);
        txtSearch.TextChanged += txtSearch_TextChanged;
        txtSearch.Enter += (s, e) => { txtSearch.Width = 320; };
        txtSearch.Leave += (s, e) =>
        {
            if (string.IsNullOrEmpty(txtSearch.Text))
                txtSearch.Width = 220;
        };

        lblSearchIcon = new Label
        {
            Text = "\U0001F50D",
            Location = new Point(8, 7),
            Size = new Size(22, 26),
            TextAlign = ContentAlignment.MiddleCenter,
            Font = new Font("Segoe UI", 10f)
        };

        cmbProjectFilter.DropDownStyle = ComboBoxStyle.DropDownList;
        cmbProjectFilter.Size = new Size(130, 28);
        cmbProjectFilter.Location = new Point(360, 6);
        cmbProjectFilter.FlatStyle = FlatStyle.Flat;
        cmbProjectFilter.SelectedIndexChanged += cmbProjectFilter_SelectedIndexChanged;

        cmbTypeFilter.DropDownStyle = ComboBoxStyle.DropDownList;
        cmbTypeFilter.Size = new Size(120, 28);
        cmbTypeFilter.Location = new Point(500, 6);
        cmbTypeFilter.FlatStyle = FlatStyle.Flat;
        cmbTypeFilter.SelectedIndexChanged += cmbTypeFilter_SelectedIndexChanged;

        btnAddEntry.Text = "+ 新增";
        btnAddEntry.FlatStyle = FlatStyle.Flat;
        btnAddEntry.FlatAppearance.BorderSize = 0;
        btnAddEntry.BackColor = Color.FromArgb(230, 230, 230);
        btnAddEntry.Size = new Size(70, 28);
        btnAddEntry.Location = new Point(640, 6);
        btnAddEntry.Click += btnAddEntry_Click;

        btnLock.Text = "\U0001F512";
        btnLock.FlatStyle = FlatStyle.Flat;
        btnLock.FlatAppearance.BorderSize = 0;
        btnLock.BackColor = Color.Transparent;
        btnLock.Size = new Size(30, 28);
        btnLock.Location = new Point(720, 6);
        btnLock.Click += (s, e) =>
        {
            AutoLockManager.Lock();
            using var auth = new AuthForm();
            if (auth.ShowDialog() != DialogResult.OK)
                Application.Exit();
        };

        toolStrip.Controls.AddRange(new Control[] {
            lblSearchIcon, txtSearch, cmbProjectFilter, cmbTypeFilter,
            btnAddEntry, btnLock
        });

        // Edit panel (starts hidden / Height=0)
        editPanel.Dock = DockStyle.Top;
        editPanel.Saved += (s, e) => RefreshEntries();
        editPanel.Cancelled += (s, e) => { /* noop */ };

        // Entry list
        flpEntries.Dock = DockStyle.Fill;
        flpEntries.FlowDirection = FlowDirection.TopDown;
        flpEntries.AutoScroll = true;
        flpEntries.Padding = new Padding(4, 4, 4, 4);
        flpEntries.WrapContents = false;
        flpEntries.BackColor = Color.FromArgb(250, 250, 250);

        // Status bar
        lblStatus.Dock = DockStyle.Bottom;
        lblStatus.Height = 26;
        lblStatus.BackColor = Color.FromArgb(245, 245, 245);
        lblStatus.TextAlign = ContentAlignment.MiddleLeft;
        lblStatus.Padding = new Padding(8, 0, 0, 0);
        lblStatus.Font = new Font("Segoe UI", 8.5f);

        // Main form
        AutoScaleMode = AutoScaleMode.Font;
        ClientSize = new Size(500, 550);
        MinimumSize = new Size(380, 400);
        KeyPreview = true;
        Text = "TestTap";
        FormClosing += MainForm_FormClosing;

        KeyDown += MainForm_KeyDown;

        Controls.Add(flpEntries);
        Controls.Add(editPanel);
        Controls.Add(toolStrip);
        Controls.Add(lblStatus);

        toolStrip.ResumeLayout(false);
        toolStrip.PerformLayout();
        ResumeLayout(false);
    }
}
```

- [ ] **Step 2: Rewrite MainForm.cs**

```csharp
using System.Diagnostics;
using System.Text.RegularExpressions;
using TestTap.Data;
using TestTap.Helpers;
using TestTap.Security;

namespace TestTap.Forms;

public partial class MainForm : Form
{
    private Config? _config;
    private int? _currentProjectId;
    private int? _currentTypeFilterId;
    private readonly Dictionary<int, string> _typeNames = new();
    private readonly Dictionary<string, int> _typeIds = new();
    private bool _refreshing;

    public MainForm()
    {
        InitializeComponent();
    }

    public void Initialize(Config config)
    {
        _config = config;
        ClientSize = new Size(config.WindowWidth, config.WindowHeight);
        LoadFilters();
        RefreshEntries();
    }

    private void LoadFilters()
    {
        _typeNames.Clear();
        _typeIds.Clear();

        cmbProjectFilter.Items.Clear();
        cmbProjectFilter.Items.Add("全部项目");
        foreach (var p in DatabaseHelper.GetAllProjects())
            cmbProjectFilter.Items.Add(p);
        cmbProjectFilter.DisplayMember = "Name";
        cmbProjectFilter.SelectedIndex = 0;

        cmbTypeFilter.Items.Clear();
        cmbTypeFilter.Items.Add("全部类型");
        foreach (var rt in DatabaseHelper.GetAllResourceTypes())
        {
            cmbTypeFilter.Items.Add(rt);
            _typeNames[rt.Id] = rt.Name;
            _typeIds[rt.Name] = rt.Id;
        }
        cmbTypeFilter.DisplayMember = "Name";
        cmbTypeFilter.SelectedIndex = 0;
    }

    private void cmbProjectFilter_SelectedIndexChanged(object? sender, EventArgs? e)
    {
        if (_refreshing) return;
        if (cmbProjectFilter.SelectedItem is Project proj)
            _currentProjectId = proj.Id;
        else
            _currentProjectId = null;
        RefreshEntries();
    }

    private void cmbTypeFilter_SelectedIndexChanged(object? sender, EventArgs? e)
    {
        if (_refreshing) return;
        if (cmbTypeFilter.SelectedItem is ResourceType rt)
            _currentTypeFilterId = rt.Id;
        else
            _currentTypeFilterId = null;
        RefreshEntries();
    }

    private void RefreshEntries()
    {
        _refreshing = true;
        _typeNames.Clear();
        foreach (var rt in DatabaseHelper.GetAllResourceTypes())
            _typeNames[rt.Id] = rt.Name;

        // If project filter changed while editing, don't reload project list
        // But do reload entry list
        flpEntries.Controls.Clear();

        var entries = GetFilteredEntries();
        var groups = entries.GroupBy(e => e.ResourceTypeId)
            .OrderBy(g => _typeNames.GetValueOrDefault(g.Key, "其他"));

        foreach (var group in groups)
        {
            var typeName = _typeNames.GetValueOrDefault(group.Key, $"类型{group.Key}");
            AddGroupToPanel(typeName, group.ToList());
        }

        UpdateStatus();
        _refreshing = false;
    }

    private List<Entry> GetFilteredEntries()
    {
        var entries = _currentProjectId.HasValue
            ? DatabaseHelper.GetEntriesByProject(_currentProjectId.Value)
            : DatabaseHelper.SearchEntries(txtSearch.Text.Trim());

        // Apply type filter
        if (_currentTypeFilterId.HasValue)
            entries = entries.Where(e => e.ResourceTypeId == _currentTypeFilterId.Value).ToList();

        // Apply search filter if not already applied
        if (_currentProjectId.HasValue && !string.IsNullOrWhiteSpace(txtSearch.Text))
        {
            var search = txtSearch.Text.Trim().ToLower();
            entries = entries.Where(e =>
                e.EntryKey.ToLower().Contains(search) ||
                (e.Notes?.ToLower().Contains(search) ?? false)
            ).ToList();
        }

        return entries;
    }

    private void AddGroupToPanel(string typeName, List<Entry> entries)
    {
        var isCollapsed = false; // session state could be tracked here
        var groupToggle = new Label
        {
            Text = $"{(isCollapsed ? "\u25B8" : "\u25BE")} {typeName} ({entries.Count})",
            Font = new Font("Segoe UI", 9f, FontStyle.Bold),
            ForeColor = Color.FromArgb(51, 51, 51),
            Padding = new Padding(8, 4, 0, 4),
            AutoSize = true,
            Cursor = Cursors.Hand,
            Margin = new Padding(0, 4, 0, 2)
        };
        var isCollapsedLocal = false;
        groupToggle.Click += (s, e) =>
        {
            isCollapsedLocal = !isCollapsedLocal;
            groupToggle.Text = $"{(isCollapsedLocal ? "\u25B8" : "\u25BE")} {typeName} ({entries.Count})";
            // Toggle visibility of cards in this group
            var toggling = false;
            foreach (Control c in flpEntries.Controls)
            {
                if (c == groupToggle) { toggling = true; continue; }
                if (c is EntryCard) { if (toggling) c.Visible = !isCollapsedLocal; }
                else toggling = false;
            }
        };
        flpEntries.Controls.Add(groupToggle);

        foreach (var entry in entries)
        {
            var decrypted = DecryptValue(entry.Value);
            var projects = DatabaseHelper.GetProjectIdsForEntry(entry.Id)
                .Select(pid => DatabaseHelper.GetProjectById(pid)?.Name ?? "")
                .Where(n => !string.IsNullOrEmpty(n))
                .ToList();
            var typeNameForEntry = _typeNames.GetValueOrDefault(entry.ResourceTypeId, "其他");

            var card = new EntryCard();
            card.LoadEntry(entry, decrypted, typeNameForEntry, projects);
            card.EntryClick += Card_Click;
            card.EntryDoubleClick += Card_DoubleClick;
            card.MouseUp += Card_MouseUp;
            flpEntries.Controls.Add(card);
        }
    }

    private static string DecryptValue(string value)
    {
        try { return DpapiEncryption.Decrypt(value); }
        catch { return "[解密失败]"; }
    }

    private void Card_Click(object? sender, EntryClickEventArgs e)
    {
        if (e.Entry == null) return;
        Clipboard.SetText(e.Value);
        FlashStatus($"已复制: {Truncate(e.Value)}");
    }

    private void Card_DoubleClick(object? sender, EntryClickEventArgs e)
    {
        if (e.Entry == null) return;
        var typeName = _typeNames.GetValueOrDefault(e.Entry.ResourceTypeId, "");
        if (typeName == "地址" && !string.IsNullOrEmpty(e.Value))
        {
            try { Process.Start(new ProcessStartInfo(e.Value) { UseShellExecute = true }); }
            catch { }
        }
        else
        {
            Clipboard.SetText(e.Value);
            FlashStatus($"已复制: {Truncate(e.Value)}");
        }
    }

    private void Card_MouseUp(object? sender, MouseEventArgs e)
    {
        if (e.Button != MouseButtons.Right) return;
        if (sender is not EntryCard card || card.Entry == null) return;

        var menu = new ContextMenuStrip();
        var entry = card.Entry;
        menu.Items.Add("编辑", null, (s, ev) =>
        {
            editPanel.ShowForEdit(entry);
        });
        menu.Items.Add("删除", null, (s, ev) =>
        {
            if (_config?.ConfirmDelete == true &&
                MessageBox.Show($"确定删除「{entry.EntryKey}」？", "确认删除",
                    MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes)
                return;
            DatabaseHelper.DeleteEntry(entry.Id);
            RefreshEntries();
        });
        menu.Items.Add("复制标识名", null, (s, ev) =>
        {
            Clipboard.SetText(entry.EntryKey);
            FlashStatus($"已复制标识名: {entry.EntryKey}");
        });
        menu.Items.Add("复制内容", null, (s, ev) =>
        {
            var val = DecryptValue(entry.Value);
            Clipboard.SetText(val);
            FlashStatus($"已复制内容: {Truncate(val)}");
        });
        menu.Show(Cursor.Position);
    }

    private void btnAddEntry_Click(object? sender, EventArgs? e)
    {
        if (cmbProjectFilter.SelectedItem is Project proj)
            editPanel.ShowForNew();
        else
        {
            // No project selected — still allow adding, user picks projects in the panel
            editPanel.ShowForNew();
        }
    }

    private void UpdateStatus()
    {
        var projName = _currentProjectId.HasValue
            ? DatabaseHelper.GetProjectById(_currentProjectId.Value)?.Name ?? "全部项目"
            : "全部项目";
        lblStatus.Text = $"{projName} · 共 {GetFilteredEntries().Count} 条记录";
    }

    private static string Truncate(string s, int max = 30) =>
        s.Length <= max ? s : s[..max] + "...";

    private void FlashStatus(string msg)
    {
        var original = lblStatus.Text;
        lblStatus.ForeColor = Color.FromArgb(0, 140, 0);
        lblStatus.Text = msg;
        var flashTimer = new System.Windows.Forms.Timer { Interval = 1500 };
        flashTimer.Tick += (s, e) =>
        {
            flashTimer.Stop();
            lblStatus.ForeColor = SystemColors.ControlText;
            lblStatus.Text = original;
        };
        flashTimer.Start();
    }

    // === Search ===

    private void txtSearch_TextChanged(object? sender, EventArgs? e)
    {
        searchTimer.Stop();
        searchTimer.Start();
    }

    private void searchTimer_Tick(object? sender, EventArgs? e)
    {
        searchTimer.Stop();
        RefreshEntries();
    }

    // === Keyboard shortcuts ===

    private void MainForm_KeyDown(object? sender, KeyEventArgs e)
    {
        if (e.Control && e.KeyCode == Keys.F)
        {
            txtSearch.Focus();
            txtSearch.SelectAll();
            e.SuppressKeyPress = true;
        }
        else if (e.Control && e.KeyCode == Keys.N)
        {
            btnAddEntry_Click(null, null);
            e.SuppressKeyPress = true;
        }
        else if (e.Control && e.KeyCode == Keys.Enter)
        {
            // Save current edit if panel is open
            if (editPanel.Height > 0)
            {
                // Trigger save by finding save button
                var saveBtn = editPanel.Controls.Find("btnSave", true).FirstOrDefault() as Button;
                saveBtn?.PerformClick();
                e.SuppressKeyPress = true;
            }
        }
        else if (e.KeyCode == Keys.Escape)
        {
            if (!string.IsNullOrEmpty(txtSearch.Text))
            {
                txtSearch.Text = "";
                e.SuppressKeyPress = true;
            }
            else if (editPanel.Height > 0)
            {
                editPanel.HidePanel();
                e.SuppressKeyPress = true;
            }
            else
            {
                Hide();
                e.SuppressKeyPress = true;
            }
        }
    }

    public void ShowAndFocusSearch()
    {
        Show();
        Activate();
        txtSearch.Focus();
        txtSearch.SelectAll();
    }

    // === Window management ===

    private void MainForm_FormClosing(object? sender, FormClosingEventArgs? e)
    {
        if (e.CloseReason == CloseReason.UserClosing)
        {
            e.Cancel = true;
            Hide();
        }
    }

    protected override void WndProc(ref Message m)
    {
        const int WM_HOTKEY = 0x0312;
        if (m.Msg == WM_HOTKEY && m.WParam.ToInt32() == HotkeyManager.HOTKEY_ID)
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
}
```

- [ ] **Step 3: Build to verify compilation**

Run: `dotnet build TestTap/TestTap.csproj`
Expected: Build succeeds with 0 errors.

---

### Task 4: Restyle Auxiliary Forms

**Files:**
- Modify: `TestTap/Forms/AuthForm.Designer.cs`
- Modify: `TestTap/Forms/SetupForm.Designer.cs`
- Modify: `TestTap/Forms/ChangePasswordForm.Designer.cs`
- Modify: `TestTap/Forms/ManageTypesForm.Designer.cs`

Update button styles, colors, and spacing to match the new visual theme.

- [ ] **Step 1: Restyle AuthForm.Designer.cs**

Read `Forms/AuthForm.Designer.cs` and add flat style + primary color to the OK button:

Look for:
```csharp
// Change btnConfirm (or btnOk) block to:
btnConfirm.FlatStyle = FlatStyle.Flat;
btnConfirm.FlatAppearance.BorderSize = 0;
btnConfirm.BackColor = Color.FromArgb(74, 144, 217);
btnConfirm.ForeColor = Color.White;

// Change btnCancel / btnExit block to:
btnCancel.FlatStyle = FlatStyle.Flat;
btnCancel.FlatAppearance.BorderSize = 0;
btnCancel.BackColor = Color.FromArgb(230, 230, 230);
```

- [ ] **Step 2: Restyle SetupForm.Designer.cs**

Read `Forms/SetupForm.Designer.cs`. Find the OK button and apply:
```csharp
btnOk.FlatStyle = FlatStyle.Flat;
btnOk.FlatAppearance.BorderSize = 0;
btnOk.BackColor = Color.FromArgb(74, 144, 217);
btnOk.ForeColor = Color.White;

btnCancel.FlatStyle = FlatStyle.Flat;
btnCancel.FlatAppearance.BorderSize = 0;
btnCancel.BackColor = Color.FromArgb(230, 230, 230);
```

- [ ] **Step 3: Restyle ChangePasswordForm.Designer.cs**

Read `Forms/ChangePasswordForm.Designer.cs`. Find OK and Cancel buttons, apply same pattern.

- [ ] **Step 4: Restyle ManageTypesForm.Designer.cs**

Read `Forms/ManageTypesForm.Designer.cs`. Find the "添加" and "删除选中类型" buttons:
```csharp
btnAddType.FlatStyle = FlatStyle.Flat;
btnAddType.FlatAppearance.BorderSize = 0;
btnAddType.BackColor = Color.FromArgb(74, 144, 217);
btnAddType.ForeColor = Color.White;

btnDeleteType.FlatStyle = FlatStyle.Flat;
btnDeleteType.FlatAppearance.BorderSize = 0;
btnDeleteType.BackColor = Color.FromArgb(230, 230, 230);
```

- [ ] **Step 5: Build**

Run: `dotnet build TestTap/TestTap.csproj`
Expected: Build succeeds with 0 errors.

---

### Task 5: Delete EntryForm Files & Clean Up

**Files:**
- Delete: `TestTap/Forms/EntryForm.cs`
- Delete: `TestTap/Forms/EntryForm.Designer.cs`

- [ ] **Step 1: Remove EntryForm files**

Run:
```powershell
Remove-Item "TestTap/Forms/EntryForm.cs" -Force
Remove-Item "TestTap/Forms/EntryForm.Designer.cs" -Force
```

- [ ] **Step 2: Build to verify no dangling references**

Run: `dotnet build TestTap/TestTap.csproj`
Expected: Build succeeds with 0 errors. (No remaining code references EntryForm.)

---

### Task 6: Final Verification

- [ ] **Step 1: Build the project**

Run: `dotnet build TestTap/TestTap.csproj -c Release`
Expected: Build succeeds with 0 errors, 0 warnings.

- [ ] **Step 2: Run existing tests**

Run: `dotnet test TestTap/TestTap.Tests/TestTap.Tests.csproj`
Expected: All tests pass.

- [ ] **Step 3: Commit**

```bash
git add -A
git commit -m "feat: redesign UI with slim panel, card entries, inline edit"
```
