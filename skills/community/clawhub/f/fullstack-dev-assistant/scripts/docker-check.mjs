#!/usr/bin/env node
/**
 * Docker 配置检查：Dockerfile 最佳实践、compose 健康检查/持久化、.dockerignore
 *
 * 用法: node docker-check.mjs [项目目录] [--dir .]
 *
 * 约定：全部用 r.assert(条件, 通过文案, 失败文案)。
 * 失败时打印的必须是“缺了什么”，不能是“已配置了什么”——
 * 否则报告里会出现「⚠️ 配置了 HEALTHCHECK」这种自我否定的证据。
 */
import fs from 'node:fs';
import path from 'node:path';
import { targetDir, report, readText, c } from './_lib.mjs';

const cwd = targetDir();
const r = report('🐳 Docker 配置检查');

/* 1. Dockerfile ------------------------------------------------------- */
r.section('Dockerfile');
const dockerfile = ['Dockerfile', 'Dockerfile.prod', 'dockerfile']
  .map((f) => path.join(cwd, f))
  .find((f) => fs.existsSync(f));

if (!dockerfile) {
  r.warn('未找到 Dockerfile（非容器化项目可忽略）');
} else {
  const content = readText(dockerfile) || '';
  const lines = content.split('\n').map((line) => line.replace(/\s+#.*$/, '').trim());
  const fromLines = lines.filter((line) => /^FROM\s+/i.test(line));
  const fromImages = fromLines.map((line) => line.replace(/^FROM\s+/i, '').split(/\s+/)[0]);

  r.ok(("" + "发现 " + (path.basename(dockerfile))));
  r.assert(
    fromLines.length >= 2,
    ("" + "多阶段构建（" + (fromLines.length) + " 个 FROM）"),
    '单阶段构建，构建工具会被打进运行镜像',
    'warn',
  );
  r.assert(/^\s*USER\s+(?!root)/im.test(content), '使用非 root 用户运行', '没有 USER 指令，容器默认以 root 运行', 'warn');
  r.assert(/\bHEALTHCHECK\b/i.test(content), '配置了 HEALTHCHECK', '没有 HEALTHCHECK，容器假死不会被发现', 'warn');
  r.assert(/\bEXPOSE\s+\d+/i.test(content), '声明了 EXPOSE', '没有 EXPOSE，端口约定只能靠文档', 'warn');

  const latest = fromImages.filter((image) => /:latest$/.test(image) || (!image.includes(':') && !image.includes('@')));
  r.assert(
    latest.length === 0,
    '基础镜像均已固定版本',
    ("" + "基础镜像未固定版本: " + (latest.join(', '))),
    'warn',
  );

  // 缓存分层：只有“先 COPY 依赖清单、再 COPY 源码”才算做到。
  // 源码复制的判定必须限定源参数是 . / ./ / *，否则 COPY package.json . 会被误当成源码复制。
  const copyPkg = lines.findIndex((line) =>
    /^COPY\s+.*(package.*json|requirements\.txt|go\.(mod|sum)|pom\.xml|Cargo\.toml)/i.test(line),
  );
  const copyAll = lines.findIndex((line) => /^COPY\s+(\.\/?|\*)\s+\S+/i.test(line));
  if (copyAll === -1) {
    r.info('没有 COPY . 全量复制，跳过缓存分层判断');
  } else if (copyPkg === -1) {
    r.warn('未先单独 COPY package*.json 等依赖清单，改依赖会整层重建');
  } else if (copyPkg < copyAll) {
    r.ok('先复制依赖清单再复制源码（利用缓存）');
  } else {
    r.warn('COPY 源码出现在 COPY 依赖清单之前，缓存分层失效');
  }

  const hasApt = /apt-get\s+install/i.test(content);
  if (hasApt) {
    r.assert(
      /apt-get\s+install[^\n]*--no-install-recommends/.test(content),
      'apt-get 使用 --no-install-recommends',
      'apt-get install 没有 --no-install-recommends，镜像会变大',
      'warn',
    );
    r.assert(
      /rm\s+-rf\s+\/var\/lib\/apt\/lists/.test(content),
      'apt-get 后清理了 /var/lib/apt/lists',
      '/var/lib/apt/lists 未清理，镜像会变大',
      'warn',
    );
  }

  const prodWarnings = [];
  if (/npm\s+ci\b[^\n]*--only=production/.test(content)) prodWarnings.push('npm 7+ 已废弃 --only=production，改用 --omit=dev');
  if (/npm\s+install\s+-g/.test(content)) prodWarnings.push('运行镜像里全局安装包会增加体积，尽量用本地依赖');
  if (/RUN\s+n(?:p)x\s+prisma\s+generate/.test(content) && /--omit=dev|--only=production/.test(content)) {
    prodWarnings.push('生产依赖安装后再跑 prisma generate 通常会失败（prisma 是 devDependency），应在构建阶段生成');
  }
  prodWarnings.forEach((msg) => r.warn(msg));

  r.assert(
    /\bCOPY\s+--chown=/.test(content) || !/^\s*USER\s+node/im.test(content),
    'COPY 与 USER node 的属主关系没有明显问题',
    '用 USER node 运行却没有 COPY --chown，挂载文件可能不可读',
    'warn',
  );
  r.assert(
    !/^\s*ENV\s+.*(SECRET|PASSWORD|TOKEN|KEY)=/im.test(content),
    'Dockerfile 中没有写死密钥',
    'Dockerfile 的 ENV 里疑似写死了密钥（改用运行时注入）',
    'warn',
  );
}

/* 2. .dockerignore ---------------------------------------------------- */
r.section('.dockerignore');
r.assert(
  fs.existsSync(path.join(cwd, '.dockerignore')),
  '.dockerignore 存在（node_modules/.git 不会进入构建上下文）',
  '未找到 .dockerignore，node_modules/.git 会被打进构建上下文',
  'warn',
);

/* 3. compose ---------------------------------------------------------- */
r.section('docker-compose');
const compose = ['docker-compose.yml', 'docker-compose.yaml', 'compose.yml', 'compose.yaml']
  .map((f) => path.join(cwd, f))
  .find((f) => fs.existsSync(f));
if (!compose) {
  r.warn('未找到 compose 文件（单镜像部署可忽略）');
} else {
  const content = readText(compose) || '';
  r.ok(("" + (path.basename(compose)) + " 存在"));
  r.assert(/restart\s*:/i.test(content), '服务配置了 restart 策略', '没有 restart 策略，进程退出后不会自动拉起', 'warn');
  r.assert(
    /healthcheck\s*:/i.test(content),
    '配置了 healthcheck（容器假死可被自动重启）',
    '未配置 healthcheck（容器假死不会被自动重启）',
    'warn',
  );
  r.assert(
    /condition\s*:\s*service_healthy/.test(content) || !/depends_on\s*:/i.test(content),
    'depends_on 使用了 service_healthy（避免启动竞态）',
    'depends_on 没有配 service_healthy，依赖服务未就绪就会先启动',
    'warn',
  );

  const persistent = /(postgres|mysql|mongo|redis|mariadb)/i.test(content);
  if (persistent) {
    r.assert(
      /volumes\s*:/i.test(content),
      '数据库/缓存服务配置了 volumes 持久化',
      '数据库/缓存服务没有 volumes，容器重建数据就丢了',
    );
    r.assert(
      !/^\s*-\s*['"]?\/var\/lib\/postgresql\/data['"]?\s*$/m.test(content),
      '数据库数据目录没有挂匿名卷',
      '数据库数据目录挂了匿名卷，容器重建后数据找不到',
      'warn',
    );
  }

  r.assert(
    !/POSTGRES_PASSWORD\s*:\s*postgres\b/.test(content) && !/MYSQL_ROOT_PASSWORD\s*:\s*root\b/.test(content),
    '没有使用默认数据库密码',
    '使用了默认数据库密码（postgres/root），必须改',
    'warn',
  );
  r.assert(
    !/(AWS_|OPENAI_|ANTHROPIC_|SECRET|TOKEN)[A-Z_]*\s*:\s*['"]?[A-Za-z0-9_\-]{16,}['"]?\s*$/m.test(content),
    'compose 中没有明文密钥',
    'compose 中有明文密钥（改用 env_file / secrets）',
    'warn',
  );
}

r.done({
  extra: [
    '',
    '生产镜像检查清单:',
    '  - 多阶段构建，运行镜像只含产物 + 生产依赖',
    '  - USER 非 root，COPY --chown',
    '  - HEALTHCHECK + compose healthcheck',
    '  - 不写死密钥，用环境变量/secret',
    '',
    c.gray('说明：缺少 Dockerfile 只提示不失败；已有 Dockerfile 的问题会记为建议项。'),
  ],
});
