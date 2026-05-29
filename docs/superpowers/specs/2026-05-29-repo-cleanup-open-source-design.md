# TestTap 仓库整理与开源发布设计

**日期:** 2026-05-29
**状态:** 设计已批准

## 概述

将 TestTap 仓库清理冗余，统一为 PyQt6 单版本，补全开源文档，发布到 GitHub。

## 决策记录

| 决策 | 结论 |
|------|------|
| 代码版本 | 仅保留 PyQt6 版，移除 C# .NET 版 |
| 目录结构 | PyQt6 内容提升到仓库根目录 |
| 文档语言 | 全部中文 |
| 文档范围 | 标准开源四件套：README + LICENSE + 架构设计 + 使用指南 |
| 许可证 | MIT |
| 历史设计文档 | 保留在 `docs/superpowers/` 供追溯 |

## 清理清单

| 项 | 说明 |
|----|------|
| `TestTap/` | 整个 C# 项目目录删除 |
| `TestTap_py/` | 内容移至根目录后删除空壳 |
| `docs/deepseek_markdown_20260518_9e6706.md` | 旧版草稿，删除 |
| `TestTap_py/config_test.json` | 测试临时配置文件，删除 |
| `.superpowers/brainstorm/` | 会话缓存目录，由 .gitignore 排除 |
| `__pycache__/` `.pytest_cache/` `build/` `dist/` | 由 .gitignore 排除 |

## 文档清单

| 文件 | 内容 |
|------|------|
| `README.md` | 项目介绍、特性、截图占位、快速开始、构建、技术栈、License |
| `LICENSE` | MIT 协议全文 |
| `docs/ARCHITECTURE.md` | 数据模型、加密策略、组件树与信号流、安全设计、打包 |
| `docs/USER_GUIDE.md` | 功能说明、使用流程、快捷键、托盘、搜索技巧 |

## 最终目录结构

```
TestTap/
├── .gitignore
├── LICENSE
├── README.md
├── main.py
├── build.spec
├── requirements.txt
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── crypto.py
│   ├── database.py
│   ├── hotkey.py
│   └── models.py
├── ui/
│   ├── __init__.py
│   ├── auth_dialog.py
│   ├── entry_card.py
│   ├── entry_panel.py
│   ├── entry_table.py
│   ├── main_window.py
│   ├── manage_types.py
│   ├── project_check_delegate.py
│   ├── settings_dialog.py
│   ├── setup_dialog.py
│   ├── sidebar.py
│   ├── type_list.py
│   └── win32_tray.py
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_config.py
│   ├── test_crypto.py
│   ├── test_database.py
│   └── test_models.py
├── resources/
│   ├── __init__.py
│   ├── app_icon.png
│   ├── icons/
│   └── style.qss
└── docs/
    ├── ARCHITECTURE.md
    ├── USER_GUIDE.md
    └── superpowers/
        ├── specs/  (历史 spec)
        └── plans/  (历史 plan)
```
