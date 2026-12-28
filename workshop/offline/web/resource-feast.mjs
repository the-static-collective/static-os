// THE FEAST synthetic planning fixtures only. No verification or event authority.
const stages=[["OFFER","What can I freely bring?"],["NEED","What does a willing recipient actually need?"],["BUILD","What small useful act could we complete together?"],["QUESTION","What do we need to learn before proceeding?"]];
function packet(v){
 const fields=["table","act","owner","check","nextTable","handoff"];
 for(const k of fields)if(typeof v[k]!=="string"||!v[k].trim()||v[k].length>500)throw Error("Complete each bounded planning field.");
 if(!["idea","invited","host-reported-willing"].includes(v.successor))throw Error("Choose successor status.");
 if(!["idea","offer","accepted-reported","delivered-reported","review-requested"].includes(v.state))throw Error("Choose act status.");
 return {schema:"feast.table/v1",table:v.table.trim(),act:v.act.trim(),owner:v.owner.trim(),check:v.check.trim(),state:v.state,nextTable:v.nextTable.trim(),handoff:v.handoff.trim(),successor:v.successor,status:"UNSENT_LOCAL_PLAN",recipientVerified:false,deliveryVerified:false,successorVerified:false,recognizedCashMinor:0,publicationAuthorized:false};
}
export {packet};
