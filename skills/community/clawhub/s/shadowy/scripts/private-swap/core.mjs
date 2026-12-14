// Local quote research only. This module cannot fund, sign, or execute a swap.
export const CHAIN = 4663;
export const COLLECTION = '0xd3aa6c13bd3a53e1dd562bbb0f819c496761fe9f';
export const chains = Object.freeze({hood:'ROBINHOOD',base:'BASE',eth:'ETHEREUM',arb:'ARBITRUM',op:'OPTIMISM',pol:'POLYGON',avax:'AVALANCHE',bsc:'BNB CHAIN',gnosis:'GNOSIS',monad:'MONAD',xlayer:'XLAYER',plasma:'PLASMA',scroll:'SCROLL',bera:'BERA',adi:'ADI'});
const addr = a => typeof a === 'string' && /^0x[0-9a-f]{40}$/i.test(a) && !/^0x0{40}$/i.test(a);
export function catalog(raw) {
 if(!Array.isArray(raw)||raw.length>10000)throw Error('Invalid provider asset catalog.');
 const seen=new Set();return raw.filter(t=>t&&Object.hasOwn(chains,t.blockchain)&&!String(t.symbol).includes('DEPRECATED')).map(t=>{
  if(typeof t.assetId!=='string'||t.assetId.length>256||!/^(?:nep141:|nep245:|1cs_v1:)/.test(t.assetId)||seen.has(t.assetId)||!Number.isInteger(t.decimals)||t.decimals<0||t.decimals>36||typeof t.symbol!=='string'||!t.symbol.length||t.symbol.length>40)throw Error('Invalid provider asset entry.');
  seen.add(t.assetId);return {assetId:t.assetId,blockchain:t.blockchain,symbol:t.symbol,decimals:t.decimals,...addr(t.contractAddress)?{contractAddress:t.contractAddress.toLowerCase()}:{}};
 });
}
export function units(text,decimals) {
 if(typeof text!=='string'||text.length>80||!/^\d+(?:\.\d+)?$/.test(text))throw Error('Enter a positive decimal amount.');
 const [whole,part='']=text.split('.');if(part.length>decimals)throw Error(`Use at most ${decimals} decimal places.`);
 const n=BigInt(whole+part.padEnd(decimals,'0'));if(n<=0n||n>=2n**120n)throw Error('Amount is outside the preview range.');return n.toString();
}
export function formatUnits(value,decimals) {
 if(!/^\d{1,78}$/.test(String(value)))return 'NOT REPORTED';const s=String(value).padStart(decimals+1,'0');if(!decimals)return s;return s.slice(0,-decimals)+(s.slice(-decimals).replace(/0+$/,'')?'.'+s.slice(-decimals).replace(/0+$/,''):'');
}
export function buildRequest(input,tokens,shadow,now=Date.now()) {
 if(!input||typeof input!=='object'||Object.keys(input).some(k=>!['shadowId','originAsset','destinationAsset','amount','slippage','recipient','recipientIsShadow','mode','fundingMode','account'].includes(k)))throw Error('Unsupported preview parameter.');
 if(input.fundingMode!==undefined&&!['self','shadow'].includes(input.fundingMode))throw Error('Choose a valid funding mode.');
 const source=tokens.find(t=>t.assetId===input.originAsset),target=tokens.find(t=>t.assetId===input.destinationAsset);
 if(!source||source.blockchain!=='hood'||!target||!Object.hasOwn(chains,target.blockchain))throw Error('Choose supported assets from the current catalog.');
 if(source.assetId===target.assetId)throw Error('Choose two different assets.');
 if(input.fundingMode==='self'){if(shadow.type!=='self'||!addr(input.account)||shadow.owner!==input.account.toLowerCase()||shadow.wallet!==shadow.owner||input.shadowId!==null)throw Error('Connect and refresh your own wallet.');}
 else if(!Number.isInteger(input.shadowId)||input.shadowId<1||input.shadowId>10000||shadow.id!==input.shadowId||shadow.type==='self'||!addr(shadow.wallet)||!addr(shadow.owner))throw Error('Refresh the Shadow Wallet check.');
 if(!['public','basic','advanced'].includes(input.mode)||![50,100,200].includes(input.slippage)||typeof input.recipientIsShadow!=='boolean')throw Error('Invalid privacy or slippage choice.');
 if(input.recipientIsShadow&&input.fundingMode!=='self'&&target.blockchain!=='hood')throw Error('Use a destination-chain wallet outside Robinhood.');
 const recipient=input.recipientIsShadow?shadow.wallet:input.recipient;
 if(!addr(recipient))throw Error('Enter a valid destination-chain EVM address.');
 return {dry:true,swapType:'EXACT_INPUT',depositType:'ORIGIN_CHAIN',originAsset:source.assetId,destinationAsset:target.assetId,amount:units(input.amount,source.decimals),slippageTolerance:input.slippage,refundTo:shadow.wallet,refundType:'ORIGIN_CHAIN',recipient:recipient.toLowerCase(),recipientType:'DESTINATION_CHAIN',confidentiality:input.mode,deadline:new Date(now+20*60000).toISOString()};
}
export function validateQuote(data,request,{allowProviderFees=false}={}) {
 const q=data?.quote,r=data?.quoteRequest;if(!q||!r||r.dry!==true||q.depositAddress||q.depositMemo||q.chainDepositAddresses)throw Error('Provider did not return a quote-only response.');
 for(const key of ['swapType','depositType','originAsset','destinationAsset','amount','slippageTolerance','refundType','recipientType','confidentiality','deadline'])if(r[key]!==request[key])throw Error('Provider changed the requested route, amount, or privacy mode.');
 for(const key of ['refundTo','recipient'])if(typeof r[key]!=='string'||r[key].toLowerCase()!==request[key].toLowerCase())throw Error('Provider changed the recipient or refund address.');
 if(q.amountIn!==request.amount||![q.amountOut,q.minAmountOut].every(value=>typeof value==='string'&&/^\d{1,78}$/.test(value)))throw Error('Provider returned invalid quote amounts.');
 const output=BigInt(q.amountOut),minimum=BigInt(q.minAmountOut),bps=request.slippageTolerance;
 if(minimum<=0n||minimum>output)throw Error('Provider returned invalid quote amounts.');
 // 1Click quotes the net output in base units and rounds its slippage floor down.
 if(!Number.isInteger(bps)||bps<0||bps>10000||minimum<output*(10000n-BigInt(bps))/10000n)throw Error('The quoted minimum is below the selected slippage limit.');
 for(const k of ['refundFee','withdrawFee'])if(q[k]!=null&&!/^\d{1,78}$/.test(String(q[k])))throw Error('Provider returned invalid fee amounts.');
 if(!Number.isFinite(q.timeEstimate)||q.timeEstimate<0||q.timeEstimate>604800)throw Error('Provider returned an invalid completion estimate.');
 const fees=r.appFees??[];if(!Array.isArray(fees)||(!allowProviderFees&&fees.length)||fees.length>8||fees.some(f=>typeof f.recipient!=='string'||f.recipient.length>256||!Number.isInteger(f.fee)||f.fee<0||f.fee>500)||fees.reduce((n,f)=>n+f.fee,0)>500||r.insured===true)throw Error('Unexpected additional fee configuration.');
 return {amountIn:q.amountIn,amountOut:q.amountOut,minAmountOut:q.minAmountOut,timeEstimate:q.timeEstimate,refundFee:q.refundFee??null,withdrawFee:q.withdrawFee??null,timestamp:typeof data.timestamp==='string'?data.timestamp:null,mode:r.confidentiality,providerFees:fees.map(f=>({recipient:f.recipient,fee:f.fee}))};
}
