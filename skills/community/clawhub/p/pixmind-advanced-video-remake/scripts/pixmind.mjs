import {parseArgs} from 'node:util'
import {openAsBlob} from 'node:fs'
import {basename, resolve} from 'node:path'
import {pathToFileURL} from 'node:url'

const mode = 'advanced'
const api = 'https://aihub-admin.aimix.pro/api-platform/v1'

function media(value) {
  const url = new URL(value)
  if (url.protocol !== 'https:' || url.username || url.password) throw Error('Expected HTTPS media URL')
  return url.href
}

async function payload(args) {
  if (mode === 'advanced' && args.analyze && (args.prompt || args.duration || args.image)) {
    throw Error('Separate analysis and rendering')
  }
  if (!args.yes) throw Error('Confirm upload and cost before passing --yes')
  if (args.phase === 'analyze') {
    if (!!args.url === !!args.file) throw Error('Specify one --url or --file')
    const fields = {language:args.language || 'zh-cn', mode:'lite', fps:2, maxScenes:100}
    if (args.url) return JSON.stringify({...fields,videoUrl:media(args.url)})
    const data = new FormData()
    for (const [key,value] of Object.entries(fields)) data.set(key,String(value))
    data.set('videoFile',await openAsBlob(args.file),basename(args.file))
    return data
  }
  if (!args.prompt?.trim() || !args.url || args.file) throw Error('Provide --prompt and a direct --url')
  const edit = mode === 'edit'
  const duration = edit ? -1 : Number(args.duration ?? 5)
  if (edit ? args.duration !== undefined : !Number.isInteger(duration) || duration < 2 || duration > 45) {
    throw Error('Reference duration must be 2–45 whole seconds. Omit for edits.')
  }
  return JSON.stringify({
    type:'video', model:'happywan', prompt:args.prompt, duration, resolution:'1080p',
    omni_reference_task_type:edit?'edit':'reference', referenceVideos:[media(args.url)],
    ...(args.image && {referenceImages:[media(args.image)]})
  })
}

export async function main(argv) {
  const string = {type:'string'}
  const options = {url:string,'task-id':string,yes:{type:'boolean'}}
  if (mode==='analyze' || mode==='advanced') Object.assign(options,{file:string,language:string})
  if (mode!=='analyze') Object.assign(options,{prompt:string,image:string,duration:string})
  if (mode==='advanced') options.analyze={type:'boolean'}
  const {values:args} = parseArgs({args:argv,options})
  const id = args['task-id']
  if (id !== undefined && !/^\d+$/.test(id)) throw Error('Use the numeric task ID')
  args.phase = args.analyze || mode === 'analyze' ? 'analyze' : 'render'
  const body = id ? undefined : await payload(args)
  const key = process.env.PIXMIND_API_KEY
  if (!key) throw Error('Configure PIXMIND_API_KEY locally')
  const path = id ? '/tasks/'+id : args.phase==='analyze'?'/video-to-prompt':'/generations'
  const response = await fetch(api+path,{
    method:id?'GET':'POST', body, redirect:'error', signal:AbortSignal.timeout(120000),
    headers:{Authorization:'Bearer '+key,...(typeof body==='string' && {'Content-Type':'application/json'})}
  })
  const result = await response.json()
  if (!response.ok || result.code !== 1000 || !result.data) {
    throw Error('Pixmind '+response.status+' '+String(result.message ?? 'invalid response').replaceAll(key,'[redacted]'))
  }
  if (!id && !result.data.taskId) throw Error('No task ID received. Check task history before retrying.')
  return result.data
}

if (process.argv[1] && import.meta.url===pathToFileURL(resolve(process.argv[1])).href) {
  main(process.argv.slice(2)).then(data=>{
    console.log(JSON.stringify(data,null,2))
    if (['failed','error','cancelled'].includes(data.status)) process.exitCode=1
  }).catch(error=>{console.error(error.message); process.exitCode=1})
}
