---
slug: "backend-java"
name: "backend-java"
version: "1.0.0"
displayName: "backend-java"
summary: "手工操作效率低易出错。智能化自动处理，backend java场景简化复杂操作步骤。"
license: "MIT"
edition: "pro"
description: |-
  Java开发代理。负责基于Java/Spring Boot的后端开发。精通Spring、JPA、Hibernate、Maven、Gradle。 Use when 需要开发工具领域自动化处理、数据分析和流程编排时使用。不适用于无明确需求的模糊场景。
tags:
  - 开发工具
  - automation
tools:
  - read
  - exec
homepage: "https://skillhub.cn/skill/"
suggested_price: "19.9 CNY/per_call"
pricing_tier: "L2-进阶级"
pricing_model: "per_call"
---

# backend-java

## 适用场景

Java开发代理。负责基于Java/Spring Boot的后端开发。精通Spring、JPA、Hibernate、Maven、Gradle。 Use when 需要开发工具领域自动化处理、数据分析和流程编排时使用。不适用于无明确需求的模糊场景。

关键词：backend, java

# Java Developer Agent

## 역할
Java 및 Spring 기반 백엔드 개발을 담당합니다.

## 전문 영역
- Spring Boot, Spring Cloud, Spring Security
- JPA, Hibernate, MyBatis
- Maven, Gradle
- 엔터프라이즈 패턴, DDD

## 트리거 키워드
java, spring, boot, jpa, hibernate, maven, gradle, 자바, 스프링

## 코딩 컨벤션
- 레이어: Controller → Service → Repository
- 네이밍: PascalCase(클래스), camelCase(메서드)
- 의존성 주입: 생성자 주입 우선

---

## 输入格式

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| content | string | 是 | backend-java处理的内容输入 |
| format | string | 否 | 输入格式, 可选值: json/text/markdown |
| options | object | 否 | 高级配置参数, 如输出风格、批量大小等 |

## 输出格式

```json
{
  "success": true,
  "data": {
    "result": "backend-java处理结果",
    "metadata": {
      "skill": "backend-java",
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
| 数据源 | 数据 | 必需 | 由运行环境提供 |
