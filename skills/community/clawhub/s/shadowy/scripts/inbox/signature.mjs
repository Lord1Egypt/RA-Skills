import {verifyMessage,parseAbi,hashMessage,BaseError,ContractFunctionRevertedError,ContractFunctionZeroDataError} from 'viem';
const abi=parseAbi(['function isValidSignature(bytes32 hash,bytes signature) view returns(bytes4)']);
// The caller chooses the trusted RPC; ordinary EOA recovery never trusts it.
export async function verifyInboxWalletSignature(client,address,message,signature,block){
 if(typeof signature!=='string'||!/^0x[0-9a-f]{2,8192}$/i.test(signature))return false;
 try{if(await verifyMessage({address,message,signature}))return true;}catch{}
 try{return (await client.readContract({address,abi,functionName:'isValidSignature',args:[hashMessage(message),signature],...block!==undefined?{blockNumber:BigInt(block)}:{}}))?.toLowerCase()==='0x1626ba7e';}
 catch(e){if(e instanceof BaseError&&e.walk(x=>x instanceof ContractFunctionRevertedError||x instanceof ContractFunctionZeroDataError))return false;throw e;}
}
