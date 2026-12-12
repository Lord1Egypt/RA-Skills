---
slug: "element-plus-vue3"
name: "element-plus-vue3"
version: "1.0.0"
displayName: "element-plus-vue3"
summary: "现有工具能力不足。增强型工具支持，element plus vue3场景支持多场景自动化处理。"
license: "MIT"
edition: "pro"
description: |-
  为Element Plus Vue 3组件库提供全面的指导，包括安装、组件、主题、国际化以及API参考。当用户询问有关Vue 3的Element Plus信息、需要使用Element Plus构建Vue 3应用程序或自定义组件样式时，请使用此指南。 Use when 需要前端开发领域自动化处理、数据分析和流程编排时使用。不适用于无明确需求的模糊场景。
tags:
  - 前端开发
  - automation
tools:
  - read
  - exec
homepage: "https://skillhub.cn/skill/"
suggested_price: "19.9 CNY/per_call"
pricing_tier: "L2-进阶级"
pricing_model: "per_call"
---

# element-plus-vue3

关键词：element, plus, vue3

## 适用场景

为Element Plus Vue 3组件库提供全面的指导，包括安装、组件、主题、国际化以及API参考。当用户询问有关Vue 3的Element Plus信息、需要使用Element Plus构建Vue 3应用程序或自定义组件样式时，请使用此指南。 Use when 需要前端开发领域自动化处理、数据分析和流程编排时使用。不适用于无明确需求的模糊场景。

## When to use this skill

Use this skill whenever the user wants to:
- Install and set up Element Plus in a Vue 3 project
- Use Element Plus components in Vue 3 applications
- Configure Element Plus (global config, i18n, theme, etc.)
- Use form components (Button, Input, Form, etc.)
- Use data display components (Table, Card, etc.)
- Use feedback components (Message, Notification, Dialog, etc.)
- Use navigation components (Menu, Tabs, etc.)
- Customize component styles and themes
- Handle component events
- Understand Element Plus API and methods
- Troubleshoot Element Plus issues

## How to use this skill

This skill is organized to match the Element Plus official documentation structure (https://element-plus.org/zh-CN/, https://element-plus.org/en-US/guide/design, https://element-plus.org/en-US/component/overview). When working with Element Plus:

1. **Identify the topic** from the user's request:
   - Installation/安装 → `examples/guide/installation.md`
   - Quick Start/快速开始 → `examples/guide/quick-start.md`
   - Design/设计 → `examples/guide/design.md`
   - Components/组件 → `examples/components/`
   - API/API 文档 → `api/`

2. **Load the appropriate example file** from the `examples/` directory:

   **Guide (使用指南)**:
   - `examples/guide/installation.md` - Installation guide
   - `examples/guide/quick-start.md` - Quick start guide
   - `examples/guide/design.md` - Design guidelines
   - `examples/guide/i18n.md` - Internationalization
   - `examples/guide/theme.md` - Theme customization
   - `examples/guide/global-config.md` - Global configuration

   **Components (组件)**:
   - `examples/components/overview.md` - Components overview
   - `examples/components/button.md` - Button component
   - `examples/components/input.md` - Input component
   - `examples/components/form.md` - Form component
   - `examples/components/table.md` - Table component
   - `examples/components/card.md` - Card component
   - `examples/components/dialog.md` - Dialog component
   - `examples/components/message.md` - Message component
   - `examples/components/notification.md` - Notification component
   - `examples/components/menu.md` - Menu component
   - `examples/components/tabs.md` - Tabs component
   - `examples/components/date-picker.md` - DatePicker component
   - `examples/components/select.md` - Select component
   - `examples/components/switch.md` - Switch component
   - `examples/components/checkbox.md` - Checkbox component
   - `examples/components/radio.md` - Radio component
   - `examples/components/upload.md` - Upload component
   - `examples/components/pagination.md` - Pagination component
   - `examples/components/tree.md` - Tree component
   - `examples/components/tree-select.md` - TreeSelect component
   - `examples/components/transfer.md` - Transfer component
   - `examples/components/descriptions.md` - Descriptions component
   - `examples/components/avatar.md` - Avatar component
   - `examples/components/badge.md` - Badge component
   - `examples/components/tag.md` - Tag component
   - `examples/components/empty.md` - Empty component
   - `examples/components/loading.md` - Loading component
   - `examples/components/popover.md` - Popover component
   - `examples/components/tooltip.md` - Tooltip component
   - `examples/components/dropdown.md` - Dropdown component
   - `examples/components/drawer.md` - Drawer component
   - `examples/components/popconfirm.md` - Popconfirm component

3. **Follow the specific instructions** in that example file for syntax, structure, and best practices

   **Important Notes**:
   - Element Plus is for Vue 3 only
   - Components use Vue 3 Composition API
   - Examples include both Options API and Composition API
   - Each example file includes key concepts, code examples, and key points

4. **Reference API documentation** in the `api/` directory when needed:
   - `api/component-api.md` - Component API reference
   - `api/props-and-events.md` - Props and events reference
   - `api/global-config.md` - Global configuration API

5. **Use templates** from the `templates/` directory:
   - `templates/installation.md` - Installation templates
   - `templates/component-usage.md` - Component usage templates
   - `templates/project-setup.md` - Project setup templates

### 1. Understanding Element Plus

Element Plus is a Vue 3 component library that provides a rich set of UI components following Element Design principles.

**Key Concepts**:
- **Vue 3 Support**: Built for Vue 3 with Composition API
- **Design System**: Follows Element Design language
- **Rich Components**: 60+ components for various use cases
- **Theme Customization**: Support for theme customization
- **i18n**: Internationalization support
- **TypeScript**: Full TypeScript support

### 2. Installation

**Using npm**:

```bash
npm install element-plus
```

**Using yarn**:

```bash
yarn add element-plus
```

**Using pnpm**:

```bash
pnpm add element-plus
```

### 3. Basic Setup

**Full Import**:

```javascript
import { createApp } from 'vue'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import App from './App.vue'

const app = createApp(App)
app.use(ElementPlus)
app.mount('#app')
```

**On-Demand Import**:

```javascript
import { ElButton, ElInput } from 'element-plus'
import 'element-plus/es/components/button/style/css'
import 'element-plus/es/components/input/style/css'
```

### Doc mapping (one-to-one with official documentation)

**Guide (指南)**:
- See guide files in `examples/guide/` or `examples/getting-started/` → https://element-plus.org/en-US/guide/design

**Components (组件)**:
- See component files in `examples/components/` → https://element-plus.org/en-US/component/overview

## Examples and Templates

This skill includes detailed examples organized to match the official documentation structure. All examples are in the `examples/` directory (see mapping above).

**To use examples:**
- Identify the topic from the user's request
- Load the appropriate example file from the mapping above
- Follow the instructions, syntax, and best practices in that file
- Adapt the code examples to your specific use case

**To use templates:**
- Reference templates in `templates/` directory for common scaffolding
- Adapt templates to your specific needs and coding style

## API Reference

Detailed API documentation is available in the `api/` directory, organized to match the official Element Plus API documentation structure:

### Component API (`api/component-api.md`)
- Component props and events
- Component methods
- Component slots

### Props and Events (`api/props-and-events.md`)
- Common props
- Common events
- Event handling

### Global Configuration (`api/global-config.md`)
- Global configuration options
- ConfigProvider usage
- Theme configuration

**To use API reference:**
1. Identify the API you need help with
2. Load the corresponding API file from the `api/` directory
3. Find the API signature, parameters, return type, and examples
4. Reference the linked example files for detailed usage patterns
5. All API files include links to relevant example files in the `examples/` directory

## Best Practices

1. **Use on-demand import**: Import only the components you need to reduce bundle size
2. **Use Composition API**: Prefer Composition API for better code organization
3. **Handle events properly**: Use proper event handlers for component interactions
4. **Customize theme**: Use theme variables for customization
5. **Follow design specs**: Follow Element Design specifications
6. **Use TypeScript**: Leverage TypeScript for better type safety

## Resources

- **Official Documentation**: https://element-plus.org/zh-CN/
- **English Documentation**: https://element-plus.org/en-US/
- **Design Guide**: https://element-plus.org/en-US/guide/design
- **Component Overview**: https://element-plus.org/en-US/component/overview
- **GitHub Repository**: https://github.com/element-plus/element-plus

## Keywords

Element Plus, element-plus, Vue 3, Vue3, UI components, component library, 组件库, 按钮, 表单, 表格, 弹窗, 消息, 通知, 菜单, 标签页, 日期选择器, 选择器, 开关, 复选框, 单选框, 上传, 分页, 树形控件, 穿梭框, 描述列表, 头像, 徽标, 标签, 空状态, 加载, 弹出框, 提示, 下拉菜单, 抽屉, 气泡确认框, Button, Form, Table, Dialog, Message, Notification, Menu, Tabs, DatePicker, Select, Switch, Checkbox, Radio, Upload, Pagination, Tree, Transfer, Descriptions, Avatar, Badge, Tag, Empty, Loading, Popover, Tooltip, Dropdown, Drawer, Popconfirm

---

## 输入格式

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| content | string | 是 | element-plus-vue3处理的内容输入 |
| format | string | 否 | 输入格式, 可选值: json/text/markdown |
| options | object | 否 | 高级配置参数, 如输出风格、批量大小等 |

## 输出格式

```json
{
  "success": true,
  "data": {
    "result": "element-plus-vue3处理结果",
    "metadata": {
      "skill": "element-plus-vue3",
      "version": "1.0.0",
      "pricing_tier": "L2-进阶级"
    }
  },
  "error": null
}
```

## 依赖说明

### 运行环境
- **Agent平台**: 支持SKILL.md的任意AI Agent（Claude Code / Cursor / Codex / Gemini CLI等）
- **操作系统**: Windows / macOS / Linux

### 依赖项
| 依赖项 | 类型 | 是否必需 | 获取方式 |
|:-------|:-----|:---------|:---------|
| LLM API | API | 必需 | 由Agent平台内置LLM提供 |