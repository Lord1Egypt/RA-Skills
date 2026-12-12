// Exercise actual pure prompt builders without importing the live runtime/server.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import ts from 'typescript';

const sourceRoot = process.env.AMBER_PRIVACY_SOURCE_ROOT || path.resolve('src');
const indexSource = fs.readFileSync(path.join(sourceRoot, 'index.ts'), 'utf8');
const ast = ts.createSourceFile('index.ts', indexSource, ts.ScriptTarget.Latest, true);
const helperPath = path.join(sourceRoot, 'call-privacy.ts');
const helperSource = fs.existsSync(helperPath) ? fs.readFileSync(helperPath, 'utf8') : '';
const transpile = source => ts.transpileModule(source, {
  compilerOptions: { target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.None },
}).outputText;

for (const builder of ['buildInboundCallScreeningInstructions', 'buildOutboundCallInstructions']) {
  for (const agentPresent of [true, false]) {
    for (const crmReady of [true, false]) {
      test(`${builder}: AGENT=${agentPresent}, CRM=${crmReady} includes bounded privacy guidance`, () => {
        const fn = ast.statements.find(n => ts.isFunctionDeclaration(n) && n.name?.text === builder);
        assert.ok(fn, 'actual runtime builder exists');
        const requestedSections = [];
        const scope = {
          AGENT_SECTIONS: agentPresent ? {} : null, crmReady,
          OPERATOR_NAME: 'Synthetic Operator', ASSISTANT_NAME: 'Synthetic Assistant', DEFAULT_CALENDAR: '',
          getAgentSection(name) {
            requestedSections.push(name);
            return name === 'Privacy and Retention' ? 'SYNTHETIC_OPERATOR_PRIVACY_POLICY' : `SECTION:${name}`;
          },
          objectiveNeedsCalendarBookingFlow: () => false,
          sanitizePromptInput: value => value,
        };
        vm.createContext(scope);
        // Remove the helper's export only; no module/network/server code executes.
        vm.runInContext(transpile(helperSource.replace(/^export /gm, '')) + transpile(fn.getText(ast)), scope);
        const output = scope[builder]({ style: 'friendly', objective: 'Ask opening hours' });
        assert.match(output, /Privacy and Retention:/);
        assert.match(output, /do not assume or claim consent was obtained/);
        assert.match(output, /stores local call transcripts even when CRM is disabled/);
        assert.match(output, /only information necessary for the call purpose/);
        assert.match(output, /Do not promise an automatic deletion deadline/);
        assert.match(output, crmReady ? /CRM is enabled:/ : /CRM is unavailable:/);
        assert.equal(output.includes('SYNTHETIC_OPERATOR_PRIVACY_POLICY'), agentPresent);
        assert.ok(!requestedSections.includes('CRM — Contact Memory'), 'do not inject unrelated CRM automation instructions');
        assert.match(output, agentPresent ? /SECTION:Personality/ : /assistant/);
        if (builder.startsWith('buildOutbound')) assert.match(output, /Ask opening hours/);
      });
    }
  }
}
