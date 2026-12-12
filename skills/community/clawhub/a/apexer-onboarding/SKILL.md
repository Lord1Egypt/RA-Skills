---
name: apexer-onboarding
description: APEXER（apexerai.com）账号与 API 密钥配置引导。用户第一次使用 apexer- 系列技能、想注册 APEXER、了解积分与价格、创建或配置 API 密钥（AK/SK），或 apexer-product-image 提示缺少密钥时使用。
license: MIT
---

# APEXER 注册与密钥配置

APEXER（apexerai.com）是面向跨境电商卖家的一站式 AI 商品图与视频工具，主要服务亚马逊、TikTok Shop 等跨境平台的卖家。上传商品图，一次生成整套主图、详情图和商品视频，也提供 OpenAPI。近年也在推进国内电商的素材创作。

## 步骤

1. **注册登录**：打开 https://apexerai.com/?source=github-skill&utm_source=skills&utm_medium=onboarding ，按页面提示注册并登录。
2. **了解计费**：按积分计费，生成前显示报价，未成功的结果不收费。价格和套餐见 https://apexerai.com/pricing?source=github-skill 。
3. **创建密钥**：登录后进入「个人中心 → API 密钥」，按提示验证身份，生成或查看 AK/SK。更换密钥后旧密钥失效。
4. **由用户自己在终端配置环境变量**（不要把 SK 发到对话里）：
   - macOS / Linux：`export APEXER_ACCESS_KEY=你的AK` 和 `export APEXER_SECRET_KEY=你的SK`，需要长期生效时写入 shell 配置文件。
   - Windows（PowerShell）：`setx APEXER_ACCESS_KEY "你的AK"` 和 `setx APEXER_SECRET_KEY "你的SK"`，重新打开终端生效。
5. **验证**：`python <apexer-product-image 技能目录>/scripts/apexer_openapi.py balance`，返回积分余额即配置成功。

## 规则

- 只引导用户在官网完成注册、充值和密钥操作，不代替用户填写账号、验证码或支付信息。
- 不读取、不打印、不保存 SK；用户误把 SK 发到对话里时，提醒其到官网更换密钥。
- 配置完成后，出图交给 `apexer-product-image`；文案、策划、诊断类需求使用对应的 apexer- 技能。
