// Browser-safe validation for the native-ETH pilot. No signing keys or RPC calls.
import {validateQuote,COLLECTION} from './core.mjs';
import {nativeAsset} from './limits.mjs';
export {nativeAsset};
const address=a=>typeof a==='string'&&/^0x[0-9a-f]{40}$/i.test(a)&&!/^0x0{40}$/i.test(a);
const word=n=>BigInt(n).toString(16).padStart(64,'0');
export function nativeFundingTransaction({owner,wallet,depositAddress,amount,sourceType='shadow'}){
 if(!['self','shadow'].includes(sourceType)||![owner,wallet,depositAddress].every(address)||depositAddress.toLowerCase()===owner.toLowerCase()||depositAddress.toLowerCase()===wallet.toLowerCase()||sourceType==='shadow'&&owner.toLowerCase()===wallet.toLowerCase()||sourceType==='self'&&owner.toLowerCase()!==wallet.toLowerCase()||typeof amount!=='string'||!/^\d{1,78}$/.test(amount)||BigInt(amount)<=0n||BigInt(amount)>=2n**256n)throw Error('Invalid native ETH funding transaction.');
 if(sourceType==='self')return {from:owner.toLowerCase(),to:depositAddress.toLowerCase(),value:'0x'+BigInt(amount).toString(16),data:'0x',chainId:'0x1237'};
 return {from:owner.toLowerCase(),to:wallet.toLowerCase(),value:'0x0',data:'0x51945447'+depositAddress.slice(2).toLowerCase().padStart(64,'0')+word(amount)+word(128)+word(0)+word(0),chainId:'0x1237'};
}
export function validateLiveQuote(data,request,shadow,now=Date.now()){
 const r=data?.quoteRequest,q=data?.quote;
 if(request.dry!==false||r?.dry!==false||request.originAsset!==nativeAsset||!q||!address(q.depositAddress)||q.depositMemo||q.chainDepositAddresses)throw Error('Unsupported live pilot quote.');
 const deposit=q.depositAddress.toLowerCase();if([shadow.owner,shadow.wallet,request.recipient,COLLECTION].some(x=>x.toLowerCase()===deposit))throw Error('Invalid provider deposit destination.');
 const clean=structuredClone(data);clean.quoteRequest.dry=true;delete clean.quote.depositAddress;delete clean.quote.depositMemo;delete clean.quote.chainDepositAddresses;
 const summary=validateQuote(clean,{...request,dry:true},{allowProviderFees:true});
 const timestamp=Date.parse(data.timestamp),deadline=Date.parse(q.deadline),inactive=Date.parse(q.timeWhenInactive),requested=Date.parse(request.deadline);
 if(!Number.isFinite(timestamp)||Math.abs(now-timestamp)>60000||![deadline,inactive,requested].every(Number.isFinite)||Math.min(deadline,inactive,requested)<now+120000)throw Error('The deposit quote is stale or too close to expiry. Request a new review.');
 return {...summary,depositAddress:deposit,deadline:new Date(Math.min(deadline,inactive,requested)).toISOString(),reviewExpiresAt:Math.min(now+90000,deadline-90000,inactive-90000,requested-90000)};
}
export function assertFundingReview(review,{owner,shadowId,now=Date.now()}){
 if(!review||review.shadow.id!==shadowId||review.shadow.owner!==owner.toLowerCase()||review.request.originAsset!==nativeAsset||review.request.dry!==false||review.request.refundTo.toLowerCase()!==review.shadow.wallet||review.quote.reviewExpiresAt<=now||!Number.isFinite(review.quote.reviewExpiresAt))throw Error('This swap review expired or belongs to another owner.');
 const expected=nativeFundingTransaction({owner,wallet:review.shadow.wallet,depositAddress:review.quote.depositAddress,amount:review.request.amount,sourceType:review.shadow.type??'shadow'});
 if(Object.keys(review.transaction).some(k=>!Object.keys(expected).includes(k))||Object.keys(expected).some(k=>review.transaction[k]!==expected[k]))throw Error('Funding transaction differs from the reviewed deposit.');
 return expected;
}
export const swapStates=Object.freeze({PENDING_DEPOSIT:'WAITING FOR DEPOSIT',KNOWN_DEPOSIT_TX:'DEPOSIT DETECTED',INCOMPLETE_DEPOSIT:'DEPOSIT INCOMPLETE',PROCESSING:'SWAP PROCESSING',SUCCESS:'SWAP COMPLETE',REFUNDED:'REFUND REPORTED',FAILED:'SWAP NEEDS ATTENTION'});
export function settlementStatus(status,quote){
 if(status?.status!=='SUCCESS')return status;
 const minimum=quote?.minAmountOut;
 if(!/^\d{1,78}$/.test(minimum)||typeof status.amountOut!=='string'||!/^\d{1,78}$/.test(status.amountOut)||BigInt(status.amountOut)<BigInt(minimum)){
  return {...status,status:'NEEDS_REVIEW',providerStatus:'SUCCESS',label:'SETTLEMENT NEEDS REVIEW',terminal:true};
 }
 return status;
}
export function checkedStatus(data,record){
 if(!data||!Object.hasOwn(swapStates,data.status))throw Error('Unrecognized swap status. Keep the saved swap reference; do not send again.');
 if(data.quoteResponse){const r=data.quoteResponse.quoteRequest,q=data.quoteResponse.quote;if(!r||!q||q.depositAddress?.toLowerCase()!==record.quote.depositAddress||['amount','originAsset','destinationAsset','confidentiality'].some(k=>r[k]!==record.request[k])||['recipient','refundTo'].some(k=>r[k]?.toLowerCase()!==record.request[k].toLowerCase()))throw Error('Provider status does not match this swap.');}
 const details=data.swapDetails??{},amount=k=>details[k]==null?null:typeof details[k]==='string'&&/^\d{1,78}$/.test(details[k])?details[k]:(()=>{throw Error('Invalid settlement amount.');})();
 // Ignore provider explorer URLs. UI constructs links only for known chains.
 const hashes=k=>Array.isArray(details[k])?details[k].slice(0,20).map(x=>x.hash).filter(x=>/^0x[0-9a-f]{64}$/i.test(x)):[];
 return settlementStatus({status:data.status,label:swapStates[data.status],amountOut:amount('amountOut'),refundedAmount:amount('refundedAmount'),depositedAmount:amount('depositedAmount'),originHashes:hashes('originChainTxHashes'),destinationHashes:hashes('destinationChainTxHashes'),terminal:['SUCCESS','REFUNDED','FAILED'].includes(data.status)},record.quote);
}
