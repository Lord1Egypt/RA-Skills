import {settlementStatus} from './funding-core.mjs';
import {formatUnits} from './core.mjs';
export const shortAddress=a=>typeof a==='string'?a.slice(0,6)+'…'+a.slice(-4):'—';
export function receivingWallet(record){const r=record.request,s=record.shadow;if(r.recipient.toLowerCase()===s.wallet)return s.type==='self'?'YOUR WALLET':'SHADOW #'+s.id;if(r.recipient.toLowerCase()===s.owner)return 'YOUR WALLET';return 'ANOTHER WALLET';}
export function swapProgress(record,asset,now=Date.now()){
 const symbol=asset?.symbol??'TOKENS',status=settlementStatus(record.status,record.quote)?.status,confirmed=record.receipt==='success',slow=record.hash&&now-(record.submittedAt??record.createdAt)>120000;
 let stage=0,title='CONFIRM IN YOUR WALLET',message='Your wallet will ask you to confirm the ETH transfer. Nothing moves until you approve it.',tone='pending';
 if(record.hash){stage=1;title='CONFIRMING YOUR DEPOSIT';message='Your transaction was sent. Waiting for Robinhood Chain confirmation.';}
 if(confirmed){stage=2;title='DEPOSIT CONFIRMED';message='Your ETH deposit is confirmed. Your '+symbol+' has not been delivered yet.';}
 if(status==='PROCESSING'){stage=2;title='SWAP IN PROGRESS';message='Your deposit was received. The provider is exchanging and delivering your '+symbol+'.';}
 if(status==='KNOWN_DEPOSIT_TX'&&!confirmed){title='DEPOSIT DETECTED';message='The provider detected your transaction. Waiting for confirmation.';}
 if(status==='PENDING_DEPOSIT'&&confirmed){title='DEPOSIT CONFIRMED';message='Your ETH transaction is confirmed. Waiting for the provider to pick up the deposit.';}
 if(status==='SUCCESS'){stage=3;tone='success';title='SWAP SUCCESSFUL';message='The provider reports delivery to '+receivingWallet(record).toLowerCase()+'.';}
 if(status==='NEEDS_REVIEW'){stage=2;tone='attention';title='SETTLEMENT NEEDS REVIEW';message='The reported payout could not be verified against the signed minimum. Keep the reference and reported amount for support. Do not send another deposit.';}
 if(status==='REFUNDED'){stage=3;tone='refund';title='SWAP REFUNDED';message='The provider reports that ETH was returned to your original funding wallet. Refund fees may apply.';}
 if(status==='INCOMPLETE_DEPOSIT'){tone='attention';title='DEPOSIT NEEDS ATTENTION';message='The provider received less than expected. Do not top up automatically; keep your swap details for support.';}
 if(status==='FAILED'){tone='attention';title='SWAP NEEDS SUPPORT';message='The provider reported a failure. A refund is not yet confirmed. Do not send another deposit.';}
 if(record.receipt==='reverted'){stage=0;tone='attention';title='TRANSACTION NOT COMPLETED';message='The funding transaction reverted. The swap was not funded by this transaction; network gas may still have been charged.';}
 if(record.phase==='REVIEW'){title='REVIEW YOUR SWAP';message='Check the quote and receiving wallet, then confirm in your wallet.';}
 const complete=status==='SUCCESS'&&record.receipt!=='reverted',terminal=record.status?.terminal===true||record.receipt==='reverted';
 return {stage,title,message,tone,terminal,complete,slow:Boolean(slow&&!terminal),slowMessage:slow&&!terminal?'This is taking longer than expected. Keep this swap reference. Do not send another deposit.':'',recipientLabel:receivingWallet(record),recipient:record.request.recipient,symbol,actualAmount:record.status?.amountOut&&asset?formatUnits(record.status.amountOut,asset.decimals):null,steps:[{label:'CONFIRM IN WALLET',done:Boolean(record.hash),active:stage===0&&!terminal},{label:'ETH DEPOSIT',done:confirmed||status==='PROCESSING'||complete,active:stage===1&&!terminal},{label:'SWAP & DELIVERY',done:complete,active:stage===2&&!terminal},{label:'RECEIVED',done:complete,active:stage===3&&complete}]};
}
