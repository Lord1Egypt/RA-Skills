# Structural checks only; never evidence of origin. All errors are fixed text.
def nonempty: type == "string" and length > 0;
def account: type == "string" and test("^[0-9]{12}$") and length == 12;
def level: IN("CRITICAL","HIGH","MEDIUM","LOW","INFORMATIONAL");
def one: if type == "array" and length == 1 then .[0]
         else error("expected exactly one finding; retain entire batch for reconciliation") end;
def ids(k): . == null or (type == "array" and all(.[]; type == "object" and (.[k]|. == null or type == "string")));
def asff:
  .SchemaVersion == "2018-10-08" and (.AwsAccountId|account) and (.Resources|ids("Id")) and
  (if .Severity.Label != null then (.Severity.Label|level)
   else (.Severity.Normalized|type == "number" and . >= 0 and . <= 100) end);
def inspector:
  (.findingArn|nonempty) and (.type|nonempty) and (.awsAccountId|account) and (.resources|ids("id")) and
  (.severity|level or . == "UNTRIAGED") and (.status|IN("ACTIVE","SUPPRESSED","CLOSED")) and
  (.inspectorScore|. == null or (type == "number" and . >= 0 and . <= 10));
def alarmstate: IN("ALARM","OK","INSUFFICIENT_DATA");
def cloudwatch:
  if has("detail-type") then
    ."detail-type" == "CloudWatch Alarm State Change" and .source == "aws.cloudwatch" and
    (.detail.alarmName|nonempty) and (.detail.state.value|alarmstate) and (.account|account) and
    ((.resources // [])|type == "array" and all(.[]; nonempty))
  else (.AlarmName|nonempty) and (.NewStateValue|alarmstate) and (.AWSAccountId|account) end;
if length != 1 or (.[0]|type) != "object" then error("expected one JSON object")
else .[0] end |
if ((has("Findings") or has("findings")) and (has("detail-type") or has("AlarmName") or has("SchemaVersion") or has("findingArn") or (has("Findings") and has("findings")))) then error("ambiguous finding envelope")
else . end |
if $family == "asff" then
  (if has("Findings") then .Findings|one else . end) | select(asff)
elif $family == "inspector2" then
  select((if has("detail-type") then
    select(.source == "aws.inspector2" and ."detail-type" == "Inspector2 Finding") | .detail
    elif has("findings") then .findings|one else . end) | inspector)
elif $family == "cloudwatch-alarm" then select(cloudwatch)
else . end
