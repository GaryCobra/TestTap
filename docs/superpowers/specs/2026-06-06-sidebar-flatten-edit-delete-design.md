# 侧边栏拍平 / 项目编辑删除

**日期:** 2026-06-06
**状态:** 设计已批准
**框架:** Python 3 + PyQt6

## 概述

对 TestTap 左侧项目侧边栏进行三项改动：
1. 去掉「📁 全部」节点的展开/折叠功能，改为扁平列表
2. 增加项目右键菜单：重命名和删除
3. 移除不再需要的树层级逻辑

---

## 方案

**选用方案 A：QListWidget 拍平**

将 `QTreeWidget` 替换为 `QListWidget`，完全消除树层级，项目平铺展示。

---

## 1. 控件替换

| 变更 | 说明 |
|------|------|
| 控件 | `QTreeWidget` → `QListWidget` |
| 项目列表 | 第 0 项固定为「📁 全部」(project_id=None)，后续按排序展示各项目 |
| 选中行为 | 选中「全部」→ `project_selected(None)`，选中具体项目 → `project_selected(project)` |
| 刷新 | `refresh()` 清空 → 重建全部项和项目项 → 恢复选中 |

## 2. 右键菜单

在 `QListWidget` 上设置 `CustomContextMenu` 策略：

| 菜单项 | 条件 | 行为 |
|-------|------|------|
| 重命名 | 选中具体项目 | `QInputDialog` 输入新名称 → `db.update_project()` → `refresh()` |
| 删除 | 选中具体项目 | `QMessageBox` 确认 → `db.delete_project()` → `refresh()` → emit `project_deleted` |

- 选中「全部」时不弹出菜单

## 3. 信号

| 信号 | 保持不变 |
|------|---------|
| `project_selected` | 选中项目时 emit |
| `project_added` | 新建项目后 emit |
| `project_deleted` | 删除项目后 emit |

## 4. 样式

`style.qss` 中 `#projectList::item` 规则适配 `QListWidget`：
- item padding、border-radius、hover/selected 高亮保持与原来一致

## 5. 受影响的文件

| 文件 | 改动类型 | 说明 |
|------|---------|------|
| `ui/sidebar.py` | **重写** | QTreeWidget → QListWidget，增加右键菜单 |
| `resources/style.qss` | 无改动 | 样式规则对 QListWidget 兼容 |

## 6. 不受影响范围

- 数据模型 (`models.py`) 无变化
- 数据库 (`database.py`) 已有 `update_project()` / `delete_project()` 方法
- 其他 UI 组件 (`main_window.py`、`entry_table.py` 等) 无变化
