# 测试约定与模板

## 测试金字塔
```
    /       \
   /   E2E   \      10% - 关键用户路径，跑通主流程
  /-----------\
 /  集成测试   \     20% - API 接口、数据库交互、模块集成
/---------------\
/   单元测试     \    70% - 工具函数、业务逻辑、纯函数，快速稳定
-----------------
```

原则：
- 快速反馈：单元测试毫秒级，集成测试秒级，E2E 可以分钟级
- 测试行为不测试实现：不要断言内部变量，测试输入输出
- 不要追求 100% 覆盖率，测试核心逻辑和容易出错的地方
- 测试要独立，每个测试不依赖其他测试的执行顺序
- 失败了要能快速定位问题，测试描述要写清楚测什么

## 测试层级与 V 模型

需求/设计阶段就要写测试计划，不要等代码写完再想。V 模型把规格与验证配对：

| 规格 | 对应验证 | 谁做 | 通过标准 |
|---|---|---|---|
| 用户需求 | 验收测试（UAT） | 用户/产品 | 验收标准逐条满足 |
| 系统/功能设计 | 系统测试 | QA/自动化 | 完整流程、异常、权限 |
| 架构/接口设计 | 集成测试 | 开发 | 模块与真实依赖协作正常 |
| 详细设计/模块 | 单元测试 | 开发 | 函数级边界与异常 |

测试阶段顺序：单测 → 集成 → 系统 → 验收；性能/安全/a11y 贯穿。
每个阶段结束留下**证据**：测试报告、失败清单、已知缺陷与接受决定。

## 一、单元测试模板

### Vitest (推荐用于 Vite/前端/Node)
```typescript
// sum.ts
export function sum(a: number, b: number) {
  return a + b;
}

// sum.test.ts
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { sum } from './sum';

describe('sum 函数', () => {
  it('两个正数相加正确', () => {
    expect(sum(1, 2)).toBe(3);
  });

  it('支持负数', () => {
    expect(sum(-1, 2)).toBe(1);
  });
});
```

运行:
```bash
npm install -D vitest
# package.json 添加 "test": "vitest run", "test:watch": "vitest"
npm test
```

### 异步函数测试
```typescript
// 异步函数测试
async function fetchUser(id: number) {
  const res = await fetch(`/api/users/${id}`);
  if (!res.ok) throw new Error('用户不存在');
  return res.json();
}

describe('fetchUser', () => {
  beforeEach(() => {
    vi.resetAllMocks();
  });

  it('成功获取用户', async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({ id: 1, name: '张三' }),
    });
    const user = await fetchUser(1);
    expect(user.name).toBe('张三');
    expect(fetch).toHaveBeenCalledWith('/api/users/1');
  });

  it('用户不存在抛出错误', async () => {
    global.fetch = vi.fn().mockResolvedValue({ ok: false });
    await expect(fetchUser(999)).rejects.toThrow('用户不存在');
  });
});
```

### React 组件测试 (Testing Library)
```tsx
import { render, screen, fireEvent } from '@testing-library/react';
import { Counter } from './Counter';

describe('Counter 组件', () => {
  it('初始计数为 0', () => {
    render(<Counter />);
    expect(screen.getByText('计数: 0')).toBeInTheDocument();
  });

  it('点击按钮计数加 1', () => {
    render(<Counter />);
    fireEvent.click(screen.getByText('加一'));
    expect(screen.getByText('计数: 1')).toBeInTheDocument();
  });
});
```

## 二、API 集成测试模板

### Fastify 接口测试
```typescript
import { describe, it, expect, beforeAll, afterAll } from 'vitest';
import { buildServer } from '../src/server';
import { prisma } from '../src/db';

describe('用户 API', () => {
  let app: Awaited<ReturnType<typeof buildServer>>;

  beforeAll(async () => {
    app = await buildServer();
    // 测试前清空数据库或用事务
    await prisma.user.deleteMany();
  });

  afterAll(async () => {
    await app.close();
    await prisma.$disconnect();
  });

  it('POST /api/users 创建用户成功', async () => {
    const res = await app.inject({
      method: 'POST',
      url: '/api/users',
      payload: { name: '测试用户', email: 'test@example.com', password: '123456' },
    });
    expect(res.statusCode).toBe(200);
    const body = JSON.parse(res.body);
    expect(body.data.email).toBe('test@example.com');
    expect(body.data.password).toBeUndefined(); // 密码不应该返回
  });

  it('GET /api/users 需要认证', async () => {
    const res = await app.inject({ method: 'GET', url: '/api/users' });
    expect(res.statusCode).toBe(401);
  });
});
```

## 三、E2E 测试模板 (Playwright)

```bash
npm install -D @playwright/test
npx playwright install
```

```typescript
// e2e/home.spec.ts
import { test, expect } from '@playwright/test';

test('首页正常加载', async ({ page }) => {
  await page.goto('/');
  // 标题存在
  await expect(page).toHaveTitle(/全栈应用/);
  // 导航栏存在
  await expect(page.getByRole('navigation')).toBeVisible();
});

test('用户登录流程', async ({ page }) => {
  await page.goto('/login');
  await page.getByLabel('邮箱').fill('test@example.com');
  await page.getByLabel('密码').fill('123456');
  await page.getByRole('button', { name: '登录' }).click();
  // 登录成功跳转到首页
  await expect(page).toHaveURL('/dashboard');
  await expect(page.getByText('欢迎回来')).toBeVisible();
});

test('创建文章流程', async ({ page }) => {
  // 先登录（可以复用登录状态）
  await page.goto('/login');
  await page.getByLabel('邮箱').fill('test@example.com');
  await page.getByLabel('密码').fill('123456');
  await page.getByRole('button', { name: '登录' }).click();

  // 去创建文章
  await page.goto('/posts/new');
  await page.getByLabel('标题').fill('测试文章');
  await page.getByLabel('内容').fill('这是文章内容');
  await page.getByRole('button', { name: '发布' }).click();

  // 跳转到文章详情页
  await expect(page).toHaveURL(/posts\/\d+/);
  await expect(page.getByText('测试文章')).toBeVisible();
});
```

配置 `playwright.config.ts`:
```typescript
import { defineConfig } from '@playwright/test';
export default defineConfig({
  testDir: './e2e',
  use: {
    baseURL: 'http://localhost:3000',
    screenshot: 'only-on-failure', // 失败才截图
    trace: 'retain-on-failure',   // 失败保留追踪信息
  },
  webServer: {
    command: 'npm run dev',
    port: 3000,
    reuseExistingServer: !process.env.CI,
  },
});
```

## 四、测试反模式（不要这么做）
1. ❌ 测试实现细节：比如去断言组件内部 state，而不是看页面显示什么
2. ❌ 过度 mock：把所有依赖都 mock 掉，测试和真实运行不一致，等于白测
3. ❌ 快照滥用：一个大快照所有东西都拍，改一行代码快照全挂，看不出到底坏了什么
4. ❌ 测试之间依赖：测试要自己准备数据、自己清理，不能依赖前一个测试创建的数据
5. ❌ 一个测试测 10 件事：一个测试只测一个场景，失败了一眼知道哪里坏了
6. ❌ 为了覆盖率写没用的测试：只写断言 true 等于 true 这种毫无意义的测试凑覆盖率
7. ❌ flaky test：测试有时候过有时候不过，一定要修，不然很快就没人相信测试了
