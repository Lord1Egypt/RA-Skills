// Portable Code-node helper for endpoint syntax only; no DNS or network access.
// Accepts ordinary DNS/localhost, IPv4 and bracketed IPv6; credentials/fragments are excluded.
function endpointSyntaxValid(value) {
 if(typeof value!=='string'||!value||value!==value.trim()||/[\s\u0000-\u001f\u007f]/.test(value))return false;
 const match=value.match(/^https?:\/\/([^/?#]+)(?:[/?][^#]*)?$/i);
 if(!match||match[1].includes('@'))return false;
 const authority=match[1];let host,port;
 if(authority.startsWith('[')){
  const parts=authority.match(/^\[([^\]]+)\](?::([0-9]+))?$/);
  if(!parts)return false;host=parts[1];port=parts[2];
  let ipv6=host;
  if(ipv6.includes('.')){
   const index=ipv6.lastIndexOf(':');
   if(index<0||!ipv4(ipv6.slice(index+1)))return false;
   ipv6=ipv6.slice(0,index+1)+'ffff:ffff';
  }
  if(!/^[0-9a-f:]+$/i.test(ipv6)||!ipv6.includes(':'))return false;
  const pieces=ipv6.split('::');if(pieces.length>2)return false;
  const groups=pieces.flatMap(p=>p?p.split(':'):[]);
  if(groups.some(g=>!g||g.length>4))return false;
  if(pieces.length===1?groups.length!==8:groups.length>=8)return false;
 }else{
  const parts=authority.match(/^([^:]+)(?::([0-9]+))?$/);if(!parts)return false;
  host=parts[1];port=parts[2];
  if(/^[0-9.]+$/.test(host)){if(!ipv4(host))return false;}
  else{
   if(host.endsWith('.'))host=host.slice(0,-1);
   if(host.length>253||!host.split('.').every(x=>/^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/i.test(x)))return false;
  }
 }
 return port===undefined||/^[0-9]+$/.test(port)&&Number(port)>=1&&Number(port)<=65535;
 function ipv4(host){const parts=host.split('.');return parts.length===4&&parts.every(p=>/^[0-9]{1,3}$/.test(p)&&Number(p)<=255);}
}
