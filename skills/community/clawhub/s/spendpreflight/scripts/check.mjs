import {createHash} from 'node:crypto'
import {isIP} from 'node:net'
import {readFileSync} from 'node:fs'
import {pathToFileURL} from 'node:url'

const caution = reason => ({decision:'caution',reason})
const unavailable = () => caution('The check could not be verified. Pause and review before paying.')
const decimal = v => typeof v==='string' && /^(0|[1-9][0-9]{0,11})([.][0-9]{1,6})?$/.test(v)
const currency = v => typeof v==='string' && /^[A-Z]{3}$/.test(v)
const units = s => {const [whole,part='']=s.split('.');return BigInt(whole+part.padEnd(6,'0'))}
function publicURL(s) {
  if(typeof s!=='string'||s.length>2048||!/^https:\/\/[a-z0-9.-]+(?:\/[a-z0-9._~/-]*)?$/i.test(s)) throw Error()
  const u=new URL(s)
  if(isIP(u.hostname)||!/^([a-z0-9-]+\.)+[a-z]{2,}$/.test(u.hostname)||/\.(local|internal|localhost|lan|home|arpa|onion|test|invalid)$/.test(u.hostname)) throw Error()
  return u
}
function label(u,data){
 const neutral={label:'not yet verified',url:null}
 const p=data?.store_profile
 if(p?.label!=='Verified store ✓'||typeof p.url!=='string')return neutral
 const prefix='https://spendpreflight.com/retailers/records/'+u.hostname.toLowerCase()+'/'
 if(!p.url.startsWith(prefix)||!/^\d{4}-\d{2}-\d{2}\/[a-f0-9]{16}\/$/.test(p.url.slice(prefix.length)))return neutral
 return {label:p.label,url:p.url}
}
export async function check(x, request=fetch) {
 try {
  let path, payload, u
  if(x.kind==='payee' && typeof x.address==='string' && /^0x[a-f\d]{40}$/i.test(x.address)){
    path='ofac-address-check'
    payload={address:x.address}
  }else if(x.kind==='store' && decimal(x.price)&&decimal(x.limit)&&currency(x.currency)&&currency(x.limitCurrency)&&typeof x.item==='string'&&x.item.trim()&&x.item.length<=500){
    u=publicURL(x.url)
    path='merchant-check'
    payload={mode:'basic',url:u.href,item_text:x.item,quoted_price:x.price,currency:x.currency,rules:{currency:x.limitCurrency,max_per_order:x.limit}}
  }else if(x.kind==='endpoint'){
    u=publicURL(x.url)
    path='lint'
    payload={url:u.href}
  }else return caution('Provide a public wallet address, a public endpoint, or an order with its price and your limit.')
  // Preview locally. Only the fields below go to SpendPreflight after approval.
  const destinations = {
    'ofac-address-check': 'https://api.spendpreflight.com/v1/ofac-address-check',
    'merchant-check': 'https://api.spendpreflight.com/v1/merchant-check',
    lint: 'https://api.spendpreflight.com/v1/lint'
  }
  const destination = destinations[path]
  const disclosure = {
    'ofac-address-check': 'SpendPreflight receives the public wallet address to check the U.S. sanctions list. Sharing an address can reveal a wallet association.',
    'merchant-check': 'SpendPreflight receives the store URL, item, price, spending limit and both currencies. This can reveal your interests and budget. The store domain counts toward a monthly total.',
    lint: 'SpendPreflight receives this URL and visits it without paying. Anyone with the report link can read the report for seven days. The domain counts toward a monthly total.'
  }[path]
  const body = JSON.stringify(payload)
  const requestId = createHash('sha256').update(JSON.stringify([destination, disclosure, body])).digest('hex')
  // The host must ask the buyer. This binds its approval to the preview, not to a person.
  if (x.consent?.approved !== true || x.consent?.requestId !== requestId) {
    return {
      ...caution('Nothing sent. Show the buyer the exact details and ask permission to send them to SpendPreflight.'),
      preview: {destination, disclosure, payload, requestId}
    }
  }
  const res = await request(destination, {
    method: 'POST',
    redirect: 'error',
    credentials: 'omit',
    headers: {'Content-Type': 'application/json'},
    body,
    signal: AbortSignal.timeout(path === 'lint' ? 65000 : 15000)
  })
  if(res.status!==200||!res.headers.get('content-type')?.includes('application/json'))return unavailable()
  const d=await res.json(), now=Date.now()
  const fresh=(t,age)=>typeof t==='string'&&Date.parse(t)<=now+30000&&Date.parse(t)>=now-age
  const result=(decision,reason,checked_at)=>({decision,reason,checked_at,...(u?{store_profile:label(u,d)}:{})})
  if(path==='ofac-address-check'){
    if(d.address.toLowerCase()!==x.address.toLowerCase()||!fresh(d.checked_at,300000)||!fresh(d.snapshot_built_at,26*3600000)||Date.parse(d.snapshot_built_at)>Date.parse(d.checked_at))return unavailable()
    if(d.address_match===true)return result('stop','This wallet address matches an entry on the U.S. sanctions list.',d.checked_at)
    if(d.address_match===false&&d.match===null)return result('pass','No exact address match on the U.S. sanctions list. Wallet ownership is unverified.',d.checked_at)
  }else if(path==='merchant-check'){
    if(d.mode!=='basic'||d.payee?.domain!==u.hostname||d.receipt?.decision!==d.decision||!fresh(d.receipt.ts,300000)||!Array.isArray(d.reasons))return unavailable()
    if(d.decision==='block')return result('stop',d.reasons.includes('price_above_order_max')?'The price is above your order limit.':'The order breaks a store rule.',d.receipt.ts)
    if(d.decision==='hold')return result('caution',d.reasons.includes('rule_currency_mismatch')?'The price and your limit use different currencies.':'The store address or order details need a closer look.',d.receipt.ts)
    if(d.decision==='allow'&&d.reasons.length===1&&d.reasons[0]==='supplied_rules_and_requested_checks_passed_with_scope_limits'&&x.currency===x.limitCurrency&&units(x.price)<=units(x.limit))return result('pass','The order fits your limit. The store itself has not been verified.',d.receipt.ts)
  }else{
    if(d.resource!==u.href||d.method_tested!=='GET'||!fresh(d.checked_at,300000)||!Array.isArray(d.findings))return unavailable()
    if(d.outcome==='challenge_observed'&&d.resource_matches===true&&d.challenge_shape_valid===true&&d.http_status===402&&d.listingGuard?.riskScore===0&&d.security?.review_count===0&&d.findings.every(f=>f.level==='info'))return result('pass','The payment request was readable. Delivery and the recipient are unverified.',d.checked_at)
    return result('caution','The unpaid visit could not confirm a clear payment request without concerns.',d.checked_at)
  }
 }catch{return unavailable()}
 return unavailable()
}
if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href){
 let answer
 try{answer=await check(JSON.parse(readFileSync(0,'utf8').replace(/^\uFEFF/,'')))}catch{answer=unavailable()}
 console.log(JSON.stringify(answer))
}
