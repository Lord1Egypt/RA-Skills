import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdtempSync,readFileSync,writeFileSync,rmSync} from 'node:fs';
import {join,posix} from 'node:path';
import {tmpdir} from 'node:os';
import {fileURLToPath} from 'node:url';
import {chrome} from '../chromium.mjs';

// Tokenize the guide's literal arguments without running a shell. Only an
// unquoted operator can redirect output, even when a word contains the same text.
const redirect = Symbol('>');
function commandTokens(line) {
  const tokens = [];
  let word, quote;
  for (const ch of line) {
    if (quote) {
      if (ch===quote) quote = undefined;
      else word += ch;
    } else if (ch==='#' && word===undefined) {
      break;
    } else if (ch==='>' || /\s/.test(ch)) {
      if (word!==undefined) tokens.push(word);
      word = undefined;
      if (ch==='>') tokens.push(redirect);
    } else {
      word ??= '';
      if (ch==='"' || ch==="'") quote = ch;
      else word += ch;
    }
  }
  assert.ok(!quote,'unclosed quote');
  if (word!==undefined) tokens.push(word);
  return tokens;
}

function domExamples(guide) {
  const pending = new Map(), examples = [];
  for (const line of guide.split(/\r?\n/)) {
    if (!/^\s*node\s/.test(line)) continue;
    const [,script,...args] = commandTokens(line);
    if (script==='{SKILL_DIR}/collect-dom.mjs') {
      const [,kinds,...options] = args;
      const output = options.pop();
      assert.equal(options.pop(),redirect,'missing collection output');
      pending.set(posix.normalize(output),{kinds,options});
    } else if (script==='{SKILL_DIR}/check-controls.mjs' || script==='{SKILL_DIR}/contrast.mjs') {
      const contrast = script==='{SKILL_DIR}/contrast.mjs';
      const input = args[contrast ? 1 : 0];
      const key = posix.normalize(input);
      const example = pending.get(key);
      assert.ok(example,'no collection for '+input);
      assert.equal(contrast,example.kinds==='contrast','wrong validator');
      if (contrast) assert.deepEqual(args,['--file',input]);
      else {
        assert.ok(args.length===3 && args[1]==='--require','missing --require');
        assert.deepEqual(new Set(args[2].split(',')),new Set(example.kinds.split(',')),'wrong required kinds');
      }
      examples.push(example);
      pending.delete(key);
    }
  }
  assert.equal(pending.size,0,'unvalidated collection');
  return examples;
}

test('DOM examples match quoted arguments, validator inputs and required kinds', () => {
  const example = "node '{SKILL_DIR}/collect-dom.mjs' 'my page.html' window,progress --width \"800\" > 'my file.json'\n"+
    'node "{SKILL_DIR}/check-controls.mjs" "my file.json" --require progress,window';
  assert.deepEqual(domExamples(example),[{kinds:'window,progress',options:['--width','800']}]);
  assert.throws(()=>domExamples(example.replace('my file.json','wrong.json')),/no collection/);
  assert.throws(()=>domExamples(example.replace('progress,window','bogus')),/wrong required kinds/);
  assert.throws(()=>domExamples(example.split('\n')[0]),/unvalidated collection/);
});

test('DOM output redirection must be an operator, not a quoted argument', () => {
  const example = 'node "{SKILL_DIR}/collect-dom.mjs" index.html window,progress > controls.json\n'+
    'node "{SKILL_DIR}/check-controls.mjs" controls.json --require window,progress';
  assert.equal(domExamples(example).length,1);
  assert.throws(()=>domExamples(example.replace('>','">"')),/missing collection output/);
});

test('DOM examples allow trailing comments and equivalent relative paths', () => {
  const example = 'node "{SKILL_DIR}/collect-dom.mjs" index.html contrast --target "#title" > colors.json\n'+
    'node "{SKILL_DIR}/contrast.mjs" --file colors.json';
  const expected = [{kinds:'contrast',options:['--target','#title']}];
  assert.deepEqual(domExamples(example.replace('colors.json','./colors.json')),expected);
  assert.deepEqual(domExamples(example.replace('\n',' # measurements\n')+' # validate'),expected);
});

test('measure a rendered project and reject source regressions',{skip:!chrome && !process.env.CI},t=>{
  const cwd = mkdtempSync(join(tmpdir(),'style project '));
  t.after(()=>rmSync(cwd,{recursive:true,force:true}));
  const run = (script,...args) => spawnSync(process.execPath,[fileURLToPath(new URL('../'+script+'.mjs',import.meta.url)),...args],{cwd,encoding:'utf8',timeout:60000});
  function verify(html, kinds, options, status=0) {
    writeFileSync(join(cwd,'index.html'),'<!DOCTYPE html>'+html);
    const r=run('collect-dom','index.html',kinds,'--wait','40',...options);
    assert.equal(r.status,0,r.stderr);
    assert.equal(JSON.parse(r.stdout).length,kinds.split(',').length);
    writeFileSync(join(cwd,'observed.json'),r.stdout);
    const result = kinds==='contrast' ? run('contrast','--file','observed.json') : run('check-controls','observed.json','--require',kinds);
    assert.equal(result.status,status,result.stderr);
    return result.stderr;
  }
  writeFileSync(join(cwd,'package.json'),JSON.stringify({repository:{url:'git+https://github.com/acme/tool.git'}}));
  const html='<style>body{background:white}h1{transition:color .3s}@media(prefers-reduced-motion:reduce){h1{transition:none}}</style>'+
    '<h1>Title</h1><button data-primary>Save</button><progress value=1 max=2></progress><output>50%</output>'+
    '<a aria-label="Home" href="https://github.com/acme/tool"><svg width=12 height=12></svg></a>';
  const changed=html.replace('50%','52%').replace('data-primary','data-primary style="margin-left:2000px"').replace('acme','evil').replace('transition:none','transition:color 1s');
  // Replay only the documented scenario and options against our own page, never the URL or shell.
  const guide = readFileSync(join(import.meta.dirname,'../references/dom.md'),'utf8');
  const covered = new Set();
  for (const {kinds,options} of domExamples(guide)) {
    verify(html,kinds,options);
    for (const kind of kinds.split(',')) covered.add(kind);
  }
  for (const kind of ['window','progress','contrast']) assert.ok(covered.has(kind),kind);
  verify(html,'window,repository,progress',['--wait','0.5']);
  const errors=verify(changed,'window,repository,progress',[],1);
  for (const id of ['window','repository','progress']) assert.match(errors,new RegExp(id));
  for (const [page,status] of [[html,0],[changed,1]]) verify(page,'motion',['--target','h1','--limit','0'],status);
  verify(html,'contrast',['--target','h1']);
  verify(html.replace('white','black'),'contrast',['--target','h1'],1);
  writeFileSync(join(cwd,'index.html'),'<h1>Transparent canvas</h1>');
  const transparent=run('collect-dom','index.html','contrast','--target','h1');
  assert.equal(transparent.status,2,transparent.stderr);
  assert.match(transparent.stderr,/No opaque CSS background/);
  assert.equal(transparent.stdout,'');
  verify('<input type=number min=1 max=4 step=2 value=3><output>3</output>','number',['--unit','']);
  verify('<input type=number min=1 max=4 step=2 value=3 data-unit=ms><output>3</output>','number',['--unit','ms']);
  verify('<input type=search value=abc><p data-source="abc!"><mark>abc</mark>!</p>','highlight',['--target','p','--query','abc']);
  verify('<input type=search value=abc><p data-source="abc abc">abc <mark>abc</mark></p>','highlight',['--target','p','--query','abc'],1);
  verify('<input type=search value=abc><p data-source="abc abc">abc <mark>abc</mark></p>','highlight',
    ['--target','p','--query','abc','--match-start','4']);
  verify('<button id=open onclick="document.querySelector(\'dialog\').showModal()">Open</button><dialog><button>OK</button></dialog>','overlay',['--target','#open','--overlay','dialog']);
  verify('<button aria-label=Test onkeydown="if(event.key===\'Escape\')tip.hidden=true">Test</button><div id=tip role=tooltip hidden>Text</div><script>const b=document.querySelector("button");document.onkeydown=b.onkeydown;b.onmouseenter=b.onfocus=()=>tip.hidden=false</script>','icon',['--target','button']);
  verify('<dialog id=d><button id=no>No</button><button id=yes>Yes</button></dialog><script>d.showModal();d.onkeydown=e=>{if(e.key==="Tab"){e.preventDefault();(document.activeElement===no?yes:no).focus()}}</script>','dialog',['--primary','#yes','--destructive','#yes']);
  assert.equal(run('collect-dom','index.html','window').status,2);
  const form='<form><label for="field">Required</label><input id="field" required></form>';
  verify(form,'validation',[]);
  verify(form.replace('for="field"','for="other"'),'validation',[],1);
  verify(form.replace('<form>','<form novalidate>'),'validation',[],1);
  const scroll='<section tabindex="0" style="height:200px;overflow:auto"><article style="height:900px">Text</article></section>';
  for (const [page,status] of [[scroll,0],[scroll.replace('overflow:auto','overflow:hidden'),1]])
    verify(page,'scroll',['--target','section','--content','article'],status);
});

test('DOM help and missing required options work without launching a browser', () => {
  const run = (...args) => spawnSync(process.execPath,[join(import.meta.dirname,'../collect-dom.mjs'),...args],{encoding:'utf8'});
  for (const [option,value] of [['limit','oops'],['limit','-1'],['limit','Infinity'],['limit','0.2'],['width','0'],['height','0.5'],['wait','NaN'],['match-start','-1'],
    ['wait','-0.5'],['wait','Infinity'],['wait','2147483648'],['width','999999999999'],['height','10000001']]) {
    const result = run('missing.html','motion','--target','p','--limit=0','--'+option+'='+value);
    assert.equal(result.status,2);
    assert.ok(result.stderr.includes('--'+option),result.stderr);
  }
  for (const args of [['--wait','0.5'],['--width','10000000'],['--wait','0'],['--height','1']]) {
    const result = run('missing.html','window',...args);
    assert.match(result.stderr,/Invalid URL/,result.stderr);
  }
  const help = run('--help');
  assert.equal(help.status,0,help.stderr);
  for (const [kind,option] of Object.entries({number:'unit',highlight:'query',motion:'limit',overlay:'overlay',dialog:'primary',contrast:'target'})) {
    assert.ok(help.stdout.includes('--'+option));
    const missing = run('missing.html',kind,...(option==='target'?[]:['--target','p']));
    assert.equal(missing.status,2);
    assert.ok(missing.stderr.includes('--'+option),missing.stderr);
  }
});
