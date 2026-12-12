import fs from "node:fs";
import path from "node:path";

const JS_TS_EXTENSIONS = [
  ".ts",
  ".tsx",
  ".mts",
  ".cts",
  ".js",
  ".jsx",
  ".mjs",
  ".cjs",
];

const DEFAULT_CONFIG = {
  projectSharedRoots: [],
  privateDirPrefixes: ["-"],
  subtreeSharedDirNames: ["-shared", "_shared", "shared", "lib", "features"],
  subtreeSharedFilePrefixes: ["-shared", "_shared"],
  promoteToProjectSharedAt: ["src/routes", "routes", "app/routes"],
  ignore: [
    "**/node_modules/**",
    "**/dist/**",
    "**/build/**",
    "**/.next/**",
    "**/.output/**",
    "**/.nitro/**",
    "**/_generated/**",
    "**/coverage/**",
    "**/*.gen.*",
  ],
  aliasOverrides: {},
};

const SEVERITY_ORDER = {
  none: 0,
  warn: 1,
  error: 2,
};

const ENTRYPOINT_BASENAMES = new Set([
  "index",
  "main",
  "client",
  "server",
  "router",
  "route",
  "layout",
  "page",
  "post",
  "get",
  "put",
  "patch",
  "delete",
  "providers",
  "__root",
]);

const SOURCE_ROOT_CANDIDATES = ["src", "app"];
const PROJECT_SHARED_DIR_CANDIDATES = ["lib", "shared", "features", "ui"];

export {
  DEFAULT_CONFIG,
  collectScanFiles,
  detectProjectSharedRoots,
  extractImportSpecifiers,
  findNearestProjectRoot,
  formatTextReport,
  parseArgs,
  parseTsConfigLikeFile,
  parseViteAliases,
  resolveImportSpecifier,
  scanColocation,
};

function parseArgs(argv) {
  const args = {
    inputPath: ".",
    configPath: null,
    format: "text",
    failOn: "none",
    includeTests: false,
    help: false,
  };

  const rest = [...argv];

  while (rest.length > 0) {
    const token = rest.shift();

    if (!token) {
      continue;
    }

    if (token === "--help" || token === "-h") {
      args.help = true;
      continue;
    }

    if (token === "--include-tests") {
      args.includeTests = true;
      continue;
    }

    if (token.startsWith("--config=")) {
      args.configPath = token.slice("--config=".length);
      continue;
    }

    if (token === "--config") {
      args.configPath = rest.shift() ?? null;
      continue;
    }

    if (token.startsWith("--format=")) {
      args.format = token.slice("--format=".length);
      continue;
    }

    if (token === "--format") {
      args.format = rest.shift() ?? args.format;
      continue;
    }

    if (token.startsWith("--fail-on=")) {
      args.failOn = token.slice("--fail-on=".length);
      continue;
    }

    if (token === "--fail-on") {
      args.failOn = rest.shift() ?? args.failOn;
      continue;
    }

    if (token.startsWith("--")) {
      throw new Error(`Unknown option: ${token}`);
    }

    args.inputPath = token;
  }

  if (!["text", "json"].includes(args.format)) {
    throw new Error(`Unsupported format: ${args.format}`);
  }

  if (!["none", "warn", "error"].includes(args.failOn)) {
    throw new Error(`Unsupported fail-on level: ${args.failOn}`);
  }

  return args;
}

async function scanColocation(options = {}) {
  const cwd = path.resolve(options.cwd ?? process.cwd());
  const inputPath = path.resolve(cwd, options.inputPath ?? ".");
  const inputStat = safeStat(inputPath);

  if (!inputStat) {
    throw new Error(`Path does not exist: ${inputPath}`);
  }

  const scanRoot = inputStat.isDirectory() ? inputPath : path.dirname(inputPath);
  const configPath = resolveConfigPath(options.configPath, scanRoot);
  const userConfig = loadConfig(configPath);
  const scanFiles = collectScanFiles(inputPath, userConfig.ignore);
  const packageGroups = new Map();

  for (const file of scanFiles) {
    const packageRoot = findNearestProjectRoot(path.dirname(file));

    if (!packageRoot) {
      continue;
    }

    const normalizedRoot = path.normalize(packageRoot);

    if (!packageGroups.has(normalizedRoot)) {
      packageGroups.set(normalizedRoot, []);
    }

    packageGroups.get(normalizedRoot).push(path.normalize(file));
  }

  const packages = [];

  for (const [packageRoot, files] of [...packageGroups.entries()].sort((a, b) =>
    a[0].localeCompare(b[0]),
  )) {
    const packageReport = analyzePackage({
      configPath,
      files,
      includeTests: options.includeTests ?? false,
      packageRoot,
      scanRoot,
      userConfig,
    });

    packages.push(packageReport);
  }

  const findings = packages.flatMap((entry) => entry.findings);
  const highestSeverity = findings.reduce(
    (current, finding) =>
      SEVERITY_ORDER[finding.severity] > SEVERITY_ORDER[current]
        ? finding.severity
        : current,
    "none",
  );

  return {
    configPath,
    inputPath,
    packages,
    summary: {
      errorCount: findings.filter((finding) => finding.severity === "error").length,
      warnCount: findings.filter((finding) => finding.severity === "warn").length,
      highestSeverity,
      packageCount: packages.length,
      scannedFileCount: scanFiles.length,
    },
  };
}

function analyzePackage({
  configPath,
  files,
  includeTests,
  packageRoot,
  scanRoot,
  userConfig,
}) {
  const config = mergeConfig(DEFAULT_CONFIG, userConfig);
  const resolverState = loadResolverState(packageRoot, config);
  const findings = [];
  const inbound = new Map();
  const nodes = new Set(files);

  for (const file of files) {
    const specifiers = extractImportSpecifiers(fs.readFileSync(file, "utf8"));

    for (const specifier of specifiers) {
      const resolution = resolveImportSpecifier({
        packageRoot,
        resolverState,
        specifier,
        sourceFile: file,
      });

      if (!resolution) {
        continue;
      }

      if (resolution.kind === "escape") {
        findings.push(
          createEdgeFinding({
            importer: file,
            packageRoot,
            reason: `${relativeToPackage(packageRoot, file)} resolves ${specifier} outside the package root`,
            ruleId: "cross-package-leak",
            severity: "error",
            suggestedMove: "Replace the local path with a workspace or package import, or move the target inside this package.",
            target: resolution.resolvedPath,
          }),
        );
        continue;
      }

      nodes.add(resolution.resolvedPath);

      if (!inbound.has(resolution.resolvedPath)) {
        inbound.set(resolution.resolvedPath, new Set());
      }

      inbound.get(resolution.resolvedPath).add(file);
    }
  }

  const packageContext = {
    configPath,
    config,
    includeTests,
    packageRoot,
    projectSharedRoots: detectProjectSharedRoots(packageRoot, config),
    scanRoot,
  };

  packageContext.projectSharedRoots = packageContext.projectSharedRoots.map((entry) =>
    path.normalize(entry),
  );
  packageContext.promoteToProjectSharedAt = detectPromotionBoundaries(
    packageRoot,
    config,
    packageContext.projectSharedRoots,
  );

  for (const file of [...nodes].sort()) {
    const importers = [...(inbound.get(file) ?? new Set())];
    const productionImporters = includeTests
      ? importers
      : importers.filter((entry) => !isTestFile(entry));

    if (productionImporters.length === 0) {
      if (shouldReportOrphan(file, packageContext, files)) {
        findings.push(
          createNodeFinding({
            currentPlacement: classifyCurrentPlacement(file, packageContext).kind,
            file,
            importerCount: 0,
            packageRoot,
            reason: `${relativeToPackage(packageRoot, file)} has no production importers in the scanned target`,
            requiredScope: null,
            ruleId: "orphan",
            severity: "warn",
            suggestedMove: "Delete the file if it is dead, or keep it near the framework entrypoint that owns it.",
          }),
        );
      }

      continue;
    }

    const current = classifyCurrentPlacement(file, packageContext);
    const required = deriveRequiredScope(productionImporters, packageContext);

    if (isCompatibleNestedSharedScope(current, required)) {
      continue;
    }

    if (
      isCompatiblePrivateDescendantScope(
        file,
        productionImporters,
        packageContext.config.privateDirPrefixes ?? [],
        current.sharedRoot ?? packageContext.packageRoot,
      )
    ) {
      continue;
    }

    const relation = comparePlacements(current, required);

    if (relation === "equal") {
      continue;
    }

    if (relation === "broader") {
      findings.push(
        createNodeFinding({
          currentPlacement: current.kind,
          file,
          importerCount: productionImporters.length,
          importers: productionImporters,
          packageRoot,
          reason: `${relativeToPackage(packageRoot, file)} lives at ${relativeToPackage(packageRoot, current.scopeDir)} but its importers only require ${relativeToPackage(packageRoot, required.scopeDir)}`,
          requiredScope: relativeToPackage(packageRoot, required.scopeDir),
          ruleId: "over-hoisted",
          severity: "warn",
          suggestedMove: suggestMove(file, current, required, packageContext),
        }),
      );
      continue;
    }

    if (isLikelyEntrypoint(file)) {
      continue;
    }

    findings.push(
      createNodeFinding({
        currentPlacement: current.kind,
        file,
        importerCount: productionImporters.length,
        importers: productionImporters,
        packageRoot,
        reason: `${relativeToPackage(packageRoot, file)} is narrower than the importer scope ${relativeToPackage(packageRoot, required.scopeDir)}`,
        requiredScope: relativeToPackage(packageRoot, required.scopeDir),
        ruleId: "illegal-reach-in",
        severity: "error",
        suggestedMove: suggestMove(file, current, required, packageContext),
      }),
    );
  }

  return {
    findings: findings.sort(compareFindings),
    packageRoot,
    scannedFiles: files.length,
  };
}

function mergeConfig(base, override = {}) {
  return {
    aliasOverrides: {
      ...(base.aliasOverrides ?? {}),
      ...(override.aliasOverrides ?? {}),
    },
    ignore: unique([
      ...(base.ignore ?? []),
      ...(Array.isArray(override.ignore) ? override.ignore : []),
    ]),
    projectSharedRoots: unique([
      ...(base.projectSharedRoots ?? []),
      ...(Array.isArray(override.projectSharedRoots)
        ? override.projectSharedRoots
        : []),
    ]),
    privateDirPrefixes: unique([
      ...(base.privateDirPrefixes ?? []),
      ...(Array.isArray(override.privateDirPrefixes)
        ? override.privateDirPrefixes
        : []),
    ]),
    promoteToProjectSharedAt: unique([
      ...(base.promoteToProjectSharedAt ?? []),
      ...(Array.isArray(override.promoteToProjectSharedAt)
        ? override.promoteToProjectSharedAt
        : []),
    ]),
    subtreeSharedDirNames: unique([
      ...(base.subtreeSharedDirNames ?? []),
      ...(Array.isArray(override.subtreeSharedDirNames)
        ? override.subtreeSharedDirNames
        : []),
    ]),
    subtreeSharedFilePrefixes: unique([
      ...(base.subtreeSharedFilePrefixes ?? []),
      ...(Array.isArray(override.subtreeSharedFilePrefixes)
        ? override.subtreeSharedFilePrefixes
        : []),
    ]),
  };
}

function loadConfig(configPath) {
  if (!configPath) {
    return {};
  }

  const content = fs.readFileSync(configPath, "utf8");
  return JSON.parse(content);
}

function resolveConfigPath(explicitConfigPath, scanRoot) {
  if (explicitConfigPath) {
    return path.resolve(scanRoot, explicitConfigPath);
  }

  const localCandidate = path.join(scanRoot, "colocation.config.json");

  if (fs.existsSync(localCandidate)) {
    return localCandidate;
  }

  const projectRoot = findNearestProjectRoot(scanRoot);

  if (!projectRoot) {
    return null;
  }

  const packageCandidate = path.join(projectRoot, "colocation.config.json");

  return fs.existsSync(packageCandidate) ? packageCandidate : null;
}

function collectScanFiles(inputPath, ignorePatterns = []) {
  const stat = safeStat(inputPath);

  if (!stat) {
    return [];
  }

  if (stat.isFile()) {
    return isJsTsFile(inputPath) ? [path.normalize(inputPath)] : [];
  }

  const files = [];
  const ignoreMatchers = ignorePatterns.map(globToRegExp);

  walk(inputPath, files, ignoreMatchers, inputPath);
  return files.sort();
}

function walk(dir, files, ignoreMatchers, rootDir) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const fullPath = path.join(dir, entry.name);
    const relativePath = toPosix(path.relative(rootDir, fullPath));

    if (isImplicitlyIgnored(fullPath, entry.name)) {
      continue;
    }

    if (matchesAny(relativePath, ignoreMatchers)) {
      continue;
    }

    if (entry.isDirectory()) {
      walk(fullPath, files, ignoreMatchers, rootDir);
      continue;
    }

    if (!isJsTsFile(fullPath)) {
      continue;
    }

    files.push(path.normalize(fullPath));
  }
}

function findNearestProjectRoot(startDir) {
  let current = path.resolve(startDir);
  let fallback = null;

  while (true) {
    if (fs.existsSync(path.join(current, "package.json"))) {
      return current;
    }

    if (!fallback && fs.existsSync(path.join(current, "node_modules"))) {
      fallback = current;
    }

    const parent = path.dirname(current);

    if (parent === current) {
      return fallback;
    }

    current = parent;
  }
}

function loadResolverState(packageRoot, config) {
  const tsConfig = loadTsConfigState(packageRoot);
  const viteAliases = loadViteAliasState(packageRoot);
  const aliasOverrides = Object.entries(config.aliasOverrides ?? {}).map(
    ([alias, target]) => ({
      alias,
      target: path.resolve(packageRoot, target),
    }),
  );

  return {
    aliasOverrides,
    baseUrl: tsConfig.baseUrl,
    pathMappings: tsConfig.pathMappings,
    viteAliases,
  };
}

function loadTsConfigState(packageRoot) {
  const candidates = [
    "tsconfig.json",
    ...fs
      .readdirSync(packageRoot)
      .filter(
        (entry) =>
          entry.startsWith("tsconfig") &&
          entry.endsWith(".json") &&
          entry !== "tsconfig.json",
      ),
  ];

  for (const candidate of candidates) {
    const filePath = path.join(packageRoot, candidate);

    if (!fs.existsSync(filePath)) {
      continue;
    }

    const parsed = parseTsConfigLikeFile(filePath);
    const compilerOptions = parsed.compilerOptions ?? {};
    const baseUrl = compilerOptions.baseUrl
      ? path.resolve(path.dirname(filePath), compilerOptions.baseUrl)
      : null;
    const pathMappings = Object.entries(compilerOptions.paths ?? {}).map(
      ([pattern, targets]) => ({
        pattern,
        targets: Array.isArray(targets)
          ? targets.map((target) => path.resolve(baseUrl ?? packageRoot, target))
          : [],
      }),
    );

    return {
      baseUrl,
      pathMappings,
    };
  }

  return {
    baseUrl: null,
    pathMappings: [],
  };
}

function parseTsConfigLikeFile(filePath) {
  const content = fs.readFileSync(filePath, "utf8");
  try {
    return JSON.parse(content);
  } catch {
    return JSON.parse(removeTrailingCommas(stripJsonComments(content)));
  }
}

function loadViteAliasState(packageRoot) {
  const candidates = [
    "vite.config.ts",
    "vite.config.mts",
    "vite.config.js",
    "vite.config.mjs",
    "vite.config.cjs",
    "vite.config.cts",
  ];

  for (const candidate of candidates) {
    const filePath = path.join(packageRoot, candidate);

    if (!fs.existsSync(filePath)) {
      continue;
    }

    return parseViteAliases(filePath, packageRoot);
  }

  return [];
}

function parseViteAliases(filePath, packageRoot) {
  const content = fs.readFileSync(filePath, "utf8");
  const aliases = [];
  const resolveRegex =
    /["']?([@A-Za-z0-9/_-]+)["']?\s*:\s*path\.resolve\(__dirname,\s*["']([^"']+)["']\s*\)/g;

  for (const match of content.matchAll(resolveRegex)) {
    aliases.push({
      alias: match[1],
      target: path.resolve(packageRoot, match[2]),
    });
  }

  return aliases;
}

function resolveImportSpecifier({
  packageRoot,
  resolverState,
  specifier,
  sourceFile,
}) {
  const candidates = [];

  if (specifier.startsWith(".")) {
    candidates.push(path.resolve(path.dirname(sourceFile), specifier));
  }

  for (const entry of resolverState.aliasOverrides) {
    if (specifier === entry.alias || specifier.startsWith(`${entry.alias}/`)) {
      const suffix = specifier.slice(entry.alias.length).replace(/^\/+/, "");
      candidates.push(path.join(entry.target, suffix));
    }
  }

  for (const entry of resolverState.viteAliases) {
    if (specifier === entry.alias || specifier.startsWith(`${entry.alias}/`)) {
      const suffix = specifier.slice(entry.alias.length).replace(/^\/+/, "");
      candidates.push(path.join(entry.target, suffix));
    }
  }

  for (const mapping of resolverState.pathMappings) {
    const resolvedTargets = expandPathMapping(mapping.pattern, mapping.targets, specifier);
    candidates.push(...resolvedTargets);
  }

  if (resolverState.baseUrl && !specifier.startsWith(".") && !specifier.startsWith("/")) {
    candidates.push(path.resolve(resolverState.baseUrl, specifier));
  }

  for (const candidate of candidates) {
    const filePath = resolveExistingFile(candidate);

    if (!filePath) {
      continue;
    }

    if (!isJsTsFile(filePath)) {
      continue;
    }

    if (!isInsideDir(filePath, packageRoot)) {
      return {
        kind: "escape",
        resolvedPath: path.normalize(filePath),
      };
    }

    return {
      kind: "local",
      resolvedPath: path.normalize(filePath),
    };
  }

  return null;
}

function expandPathMapping(pattern, targets, specifier) {
  const patternStarCount = countStars(pattern);

  if (patternStarCount > 1) {
    return [];
  }

  if (patternStarCount === 0) {
    if (pattern !== specifier) {
      return [];
    }

    return targets;
  }

  const [prefix, suffix] = pattern.split("*");

  if (!specifier.startsWith(prefix) || !specifier.endsWith(suffix)) {
    return [];
  }

  const wildcardValue = specifier.slice(prefix.length, specifier.length - suffix.length);

  return targets.map((target) => target.replace("*", wildcardValue));
}

function resolveExistingFile(basePath) {
  const directCandidates = [
    basePath,
    ...JS_TS_EXTENSIONS.map((extension) => `${basePath}${extension}`),
    ...JS_TS_EXTENSIONS.map((extension) => path.join(basePath, `index${extension}`)),
  ];

  for (const candidate of directCandidates) {
    const stat = safeStat(candidate);

    if (stat?.isFile()) {
      return candidate;
    }
  }

  return null;
}

function extractImportSpecifiers(content) {
  const specifiers = [];
  const regex =
    /\b(?:import|export)\b[\s\S]*?\bfrom\s*["']([^"']+)["']|\bimport\s*["']([^"']+)["']|\bimport\s*\(\s*["']([^"']+)["']\s*\)/g;

  for (const match of content.matchAll(regex)) {
    const specifier = match[1] ?? match[2] ?? match[3];

    if (specifier) {
      specifiers.push(specifier);
    }
  }

  return specifiers;
}

function detectProjectSharedRoots(packageRoot, config) {
  const roots = new Set(
    (config.projectSharedRoots ?? []).map((entry) =>
      path.normalize(path.resolve(packageRoot, entry)),
    ),
  );

  for (const sourceRoot of ["", ...SOURCE_ROOT_CANDIDATES]) {
    for (const sharedDir of PROJECT_SHARED_DIR_CANDIDATES) {
      const candidate = sourceRoot
        ? path.join(packageRoot, sourceRoot, sharedDir)
        : path.join(packageRoot, sharedDir);

      if (safeStat(candidate)?.isDirectory()) {
        roots.add(path.normalize(candidate));
      }
    }
  }

  return [...roots].sort();
}

function detectPromotionBoundaries(packageRoot, config, projectSharedRoots) {
  const boundaries = new Set(
    (config.promoteToProjectSharedAt ?? []).map((entry) =>
      path.normalize(path.resolve(packageRoot, entry)),
    ),
  );

  boundaries.add(packageRoot);
  return [...boundaries].sort();
}

function classifyCurrentPlacement(file, context) {
  for (const projectSharedRoot of [...context.projectSharedRoots].sort(
    (a, b) => b.length - a.length,
  )) {
    if (isInsideDir(file, projectSharedRoot)) {
      const scopeDir = path.dirname(file);

      return {
        kind:
          scopeDir === projectSharedRoot
            ? "project-shared-root"
            : "project-shared-nested",
        scopeDir,
        sharedRoot: projectSharedRoot,
      };
    }
  }

  const prefixes = context.config.subtreeSharedFilePrefixes ?? [];
  const basename = path.basename(file, path.extname(file));

  if (prefixes.some((prefix) => basename.startsWith(prefix))) {
    return {
      kind: "subtree-shared",
      scopeDir: path.dirname(file),
    };
  }

  let current = path.dirname(file);

  while (isInsideDir(current, context.packageRoot) && current !== context.packageRoot) {
    const name = path.basename(current);

    if ((context.config.subtreeSharedDirNames ?? []).includes(name)) {
      return {
        kind: "subtree-shared",
        scopeDir: path.dirname(current),
      };
    }

    current = path.dirname(current);
  }

  return {
    kind: "local",
    scopeDir: path.dirname(file),
  };
}

function deriveRequiredScope(importers, context) {
  const importerDirs = importers.map((importer) => path.dirname(importer));
  const rawScopeDir =
    importerDirs.length === 1 ? importerDirs[0] : commonAncestor(importerDirs);

  if (!rawScopeDir) {
    return {
      kind: "project-shared",
      scopeDir: context.packageRoot,
    };
  }

  if (
    importers.length > 1 &&
    context.promoteToProjectSharedAt.some(
      (entry) => path.normalize(entry) === path.normalize(rawScopeDir),
    )
  ) {
    return {
      kind: "project-shared",
      scopeDir: context.packageRoot,
    };
  }

  return {
    kind: "scoped",
    scopeDir: rawScopeDir,
  };
}

function compareScopes(currentScopeDir, requiredScopeDir) {
  const current = path.normalize(currentScopeDir);
  const required = path.normalize(requiredScopeDir);

  if (current === required) {
    return "equal";
  }

  if (isInsideDir(required, current)) {
    return "broader";
  }

  return "narrower";
}

function comparePlacements(current, required) {
  if (
    current.kind === "project-shared-root" &&
    current.sharedRoot &&
    !isInsideDir(required.scopeDir, current.sharedRoot)
  ) {
    return "broader";
  }

  return compareScopes(current.scopeDir, required.scopeDir);
}

function isCompatibleNestedSharedScope(current, required) {
  if (current.kind !== "project-shared-nested") {
    return false;
  }

  if (!current.sharedRoot) {
    return false;
  }

  return !isInsideDir(required.scopeDir, current.sharedRoot);
}

function isCompatiblePrivateDescendantScope(
  file,
  importers,
  privateDirPrefixes,
  boundaryDir,
) {
  const owner = findPrivateOwnerScope(file, boundaryDir, privateDirPrefixes);

  if (!owner) {
    return false;
  }

  return importers.every((importer) => isInsideDir(path.dirname(importer), owner.ownerDir));
}

function suggestMove(file, current, required, context) {
  if (required.kind === "project-shared") {
    const roots = context.projectSharedRoots.map((entry) =>
      relativeToPackage(context.packageRoot, entry),
    );

    if (roots.length > 0) {
      return `Move ${relativeToPackage(context.packageRoot, file)} into a project shared root such as ${roots.join(", ")}.`;
    }

    return `Move ${relativeToPackage(context.packageRoot, file)} into a package-wide shared area.`;
  }

  if (current.kind === "local" && path.dirname(file) !== required.scopeDir) {
    return `Move ${relativeToPackage(context.packageRoot, file)} next to its owning scope under ${relativeToPackage(context.packageRoot, required.scopeDir)}.`;
  }

  return `Move ${relativeToPackage(context.packageRoot, file)} closer to ${relativeToPackage(context.packageRoot, required.scopeDir)}.`;
}

function shouldReportOrphan(file, context, scanFiles) {
  if (!scanFiles.includes(file)) {
    return false;
  }

  const placement = classifyCurrentPlacement(file, context);

  if (placement.kind === "local") {
    return false;
  }

  if (isLikelyEntrypoint(file)) {
    return false;
  }

  if (file.includes(`${path.sep}__tests__${path.sep}`) || isTestFile(file)) {
    return false;
  }

  return true;
}

function isLikelyEntrypoint(file) {
  const basename = path.basename(file, path.extname(file));
  return ENTRYPOINT_BASENAMES.has(basename) || file.endsWith("routeTree.gen.ts");
}

function createEdgeFinding({
  importer,
  packageRoot,
  reason,
  ruleId,
  severity,
  suggestedMove,
  target,
}) {
  return {
    currentPlacement: null,
    importer: relativeToPackage(packageRoot, importer),
    importerCount: 1,
    importers: [relativeToPackage(packageRoot, importer)],
    packageRoot: path.normalize(packageRoot),
    reason,
    requiredScope: null,
    ruleId,
    severity,
    suggestedMove,
    target,
  };
}

function createNodeFinding({
  currentPlacement,
  file,
  importerCount,
  importers = [],
  packageRoot,
  reason,
  requiredScope,
  ruleId,
  severity,
  suggestedMove,
}) {
  return {
    currentPlacement,
    importerCount,
    importers: importers.map((entry) => relativeToPackage(packageRoot, entry)),
    packageRoot: path.normalize(packageRoot),
    reason,
    requiredScope,
    ruleId,
    severity,
    suggestedMove,
    target: relativeToPackage(packageRoot, file),
  };
}

function compareFindings(left, right) {
  if (SEVERITY_ORDER[left.severity] !== SEVERITY_ORDER[right.severity]) {
    return SEVERITY_ORDER[right.severity] - SEVERITY_ORDER[left.severity];
  }

  if (left.ruleId !== right.ruleId) {
    return left.ruleId.localeCompare(right.ruleId);
  }

  return left.target.localeCompare(right.target);
}

function formatTextReport(report) {
  const lines = [];

  lines.push(`Scanned ${report.summary.scannedFileCount} files across ${report.summary.packageCount} package(s).`);

  if (!report.summary.errorCount && !report.summary.warnCount) {
    lines.push("No colocation findings.");
    return lines.join("\n");
  }

  lines.push(
    `Findings: ${report.summary.errorCount} error(s), ${report.summary.warnCount} warning(s).`,
  );

  for (const packageEntry of report.packages) {
    if (packageEntry.findings.length === 0) {
      continue;
    }

    lines.push("");
    lines.push(`Package: ${packageEntry.packageRoot}`);

    for (const finding of packageEntry.findings) {
      lines.push(
        `- [${finding.severity}] ${finding.ruleId}: ${finding.target}`,
      );
      lines.push(`  ${finding.reason}`);

      if (finding.requiredScope) {
        lines.push(`  requiredScope: ${finding.requiredScope}`);
      }

      if (finding.importers.length > 0) {
        const preview = finding.importers.slice(0, 3).join(", ");
        const suffix =
          finding.importers.length > 3
            ? ` (+${finding.importers.length - 3} more)`
            : "";
        lines.push(`  importers: ${preview}${suffix}`);
      }

      lines.push(`  suggestedMove: ${finding.suggestedMove}`);
    }
  }

  return lines.join("\n");
}

function commonAncestor(dirs) {
  if (dirs.length === 0) {
    return null;
  }

  const split = dirs.map((entry) => path.resolve(entry).split(path.sep));
  const shared = [];

  for (let index = 0; ; index += 1) {
    const part = split[0][index];

    if (part == null) {
      break;
    }

    if (!split.every((entry) => entry[index] === part)) {
      break;
    }

    shared.push(part);
  }

  if (shared.length === 0) {
    return null;
  }

  const joined = shared.join(path.sep);
  return joined === "" ? path.sep : joined;
}

function findPrivateOwnerScope(file, boundaryDir, privateDirPrefixes) {
  let current = path.dirname(file);

  while (isInsideDir(current, boundaryDir) && current !== boundaryDir) {
    const baseName = path.basename(current);

    if (privateDirPrefixes.some((prefix) => baseName.startsWith(prefix))) {
      return {
        ownerDir: path.dirname(current),
        privateDir: current,
      };
    }

    current = path.dirname(current);
  }

  return null;
}

function isInsideDir(candidatePath, dirPath) {
  const relative = path.relative(dirPath, candidatePath);
  return relative === "" || (!relative.startsWith("..") && !path.isAbsolute(relative));
}

function relativeToPackage(packageRoot, targetPath) {
  const relative = path.relative(packageRoot, targetPath);
  return relative === "" ? "." : toPosix(relative);
}

function isJsTsFile(filePath) {
  return JS_TS_EXTENSIONS.includes(path.extname(filePath));
}

function isTestFile(filePath) {
  return (
    /\.(test|spec)\.[cm]?[jt]sx?$/.test(filePath) ||
    filePath.includes(`${path.sep}__tests__${path.sep}`)
  );
}

function safeStat(targetPath) {
  try {
    return fs.statSync(targetPath);
  } catch {
    return null;
  }
}

function unique(values) {
  return [...new Set(values)];
}

function countStars(value) {
  return [...value].filter((char) => char === "*").length;
}

function toPosix(value) {
  return value.split(path.sep).join("/");
}

function matchesAny(value, regexes) {
  return regexes.some((regex) => regex.test(value));
}

function globToRegExp(pattern) {
  const normalizedPattern = toPosix(pattern).replace(/^\*\*\//, "(?:.*/)?");
  const escaped = normalizedPattern
    .replace(/[.+^${}()|[\]\\]/g, "\\$&")
    .replace(/\*\*/g, "__DOUBLE_STAR__")
    .replace(/\*/g, "[^/]*")
    .replace(/__DOUBLE_STAR__/g, ".*");

  return new RegExp(`^${escaped}$`);
}

function isImplicitlyIgnored(fullPath, entryName) {
  if (/\.(gen)\.[^.]+$/.test(entryName)) {
    return true;
  }

  const segments = fullPath.split(path.sep);
  return segments.some((segment) =>
    [
      "node_modules",
      "dist",
      "build",
      ".next",
      ".output",
      ".nitro",
      "coverage",
      "_generated",
    ].includes(segment),
  );
}

function stripJsonComments(content) {
  let result = "";
  let index = 0;
  let inString = false;
  let stringQuote = "";

  while (index < content.length) {
    const current = content[index];
    const next = content[index + 1];

    if (inString) {
      result += current;

      if (current === "\\") {
        result += next ?? "";
        index += 2;
        continue;
      }

      if (current === stringQuote) {
        inString = false;
      }

      index += 1;
      continue;
    }

    if (current === '"' || current === "'") {
      inString = true;
      stringQuote = current;
      result += current;
      index += 1;
      continue;
    }

    if (current === "/" && next === "/") {
      index += 2;

      while (index < content.length && content[index] !== "\n") {
        index += 1;
      }

      continue;
    }

    if (current === "/" && next === "*") {
      index += 2;

      while (index < content.length) {
        if (content[index] === "*" && content[index + 1] === "/") {
          index += 2;
          break;
        }

        index += 1;
      }

      continue;
    }

    result += current;
    index += 1;
  }

  return result;
}

function removeTrailingCommas(content) {
  let result = "";
  let index = 0;
  let inString = false;
  let stringQuote = "";

  while (index < content.length) {
    const current = content[index];

    if (inString) {
      result += current;

      if (current === "\\") {
        result += content[index + 1] ?? "";
        index += 2;
        continue;
      }

      if (current === stringQuote) {
        inString = false;
      }

      index += 1;
      continue;
    }

    if (current === '"' || current === "'") {
      inString = true;
      stringQuote = current;
      result += current;
      index += 1;
      continue;
    }

    if (current === ",") {
      let lookahead = index + 1;

      while (lookahead < content.length && /\s/.test(content[lookahead])) {
        lookahead += 1;
      }

      if (content[lookahead] === "}" || content[lookahead] === "]") {
        index += 1;
        continue;
      }
    }

    result += current;
    index += 1;
  }

  return result;
}
