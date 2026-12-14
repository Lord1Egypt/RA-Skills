import {assertFundingReview} from './funding-core.mjs';
const fingerprint=r=>JSON.stringify([r.id,r.shadow.id,r.shadow.owner,r.shadow.wallet,r.shadow.context,r.request,r.quote,r.transaction]);
export async function sendReviewedFunding({review:originalReview,provider,api,now=Date.now,onHash,onPrompt=()=>{},assertActive=()=>{}}){
 if(typeof onHash!=='function')throw Error('Provide a durable onHash callback before funding.');const review=JSON.parse(JSON.stringify(originalReview));
 async function owner(){const [accounts,chain]=await Promise.all([provider.request({method:'eth_accounts'}),provider.request({method:'eth_chainId'})]);if(accounts?.[0]?.toLowerCase()!==review.shadow.owner||Number(chain)!==4663)throw Error('Switch to the reviewed owner wallet on Robinhood Chain.');return accounts[0].toLowerCase();}
 const account=await owner();assertFundingReview(review,{owner:account,shadowId:review.shadow.id,now:now()});
 assertActive();
 const fresh=JSON.parse(JSON.stringify(await api('preflight',{id:review.id,account})));if(fresh.phase!=='SIGNING'||fresh.hash||!/^[a-f0-9]{64}$/.test(fresh.signingAttempt??''))throw Error('Preflight did not acquire a unique signing hold. Resume the saved swap.');
 let hash,handedToWallet=false;
 try{
  if(fingerprint(fresh)!==fingerprint(review))throw Error('The funding review changed. Reopen its saved reference.');
  await onPrompt(JSON.parse(JSON.stringify(fresh)));
  await owner();
  const transaction=assertFundingReview(fresh,{owner:account,shadowId:review.shadow.id,now:now()});
  assertActive();
  handedToWallet=true;
  hash=await provider.request({method:'eth_sendTransaction',params:[transaction]});
 }catch(error){
  if(handedToWallet&&error?.code!==4001)throw error;
  // Only this successful preflight acquired the hold. Release it when this attempt could not send.
  let restored;
  try{restored=await api('rejected',{id:review.id,account,signingAttempt:fresh.signingAttempt});}catch{/* Keep the hold until storage confirms release. */}
  if(restored?.phase!=='REVIEW'||restored.id!==review.id||restored.hash){
   throw Object.assign(Error('The wallet sent no transaction in this attempt. The signing hold could not be confirmed as released. Resume this swap before trying again.',{cause:error}),{signingHoldUnconfirmed:true});
  }
  const failure=Object.assign(Error(error?.message||'Funding stopped before submission.',{cause:error}),{reviewRestored:true});
  if(handedToWallet){failure.definitelyRejected=true;failure.code=4001;}
  throw failure;
 }
 if(!/^0x[0-9a-f]{64}$/i.test(hash))throw Error('Wallet returned no valid hash. Resume this swap and check your wallet activity; do not send again.');
 // Persist immediately, before any subsequent network request can fail.
 let persistenceError;try{await onHash(hash);}catch(e){persistenceError=e;}let recorded;try{recorded=await api('submitted',{id:review.id,hash});}catch{/* Preserve the known hash and hold for recovery. */}if(persistenceError)throw Object.assign(Error('Funding was sent. Local hash persistence failed; recover the attached hash, never send again.',{cause:persistenceError}),{hash,submitted:true,record:recorded??{...fresh,phase:'SUBMITTED',hash}});
 return {hash,record:recorded??{...fresh,phase:'SUBMITTED',hash}};
}
