# Extract a table from a public financial PDF

Use this workflow when you have a public PDF and need its native tables as JSON rows, for example to compare reported assets across central bank releases. Each returned table includes original cell text and page provenance. The extractor covers the first ten pages and up to twenty candidate tables. Review table boundaries and units before using values in a spreadsheet. Scanned pages need a separate OCR workflow.

1. Use the public [Federal Reserve balance sheet report](https://www.federalreserve.gov/publications/files/balance_sheet_developments_report_202412.pdf) or another public PDF whose table is within the supported pages.
2. Request an unsigned quote with the same URL you plan to use. This example only requests payment terms and never signs a payment.

   ```sh
   curl -i --fail-with-body https://api.lrsinteractive.co/v1/document/tables \
     -H 'Content-Type: application/json' \
     --data '{"url":"https://www.federalreserve.gov/publications/files/balance_sheet_developments_report_202412.pdf"}'
   ```

3. Expect HTTP 402. Use the live `PAYMENT-REQUIRED` quote to check the endpoint, Base USDC, recipient and total. If the wallet owner has authorized the call, use an existing x402 client configured to enforce the approved amount. The trial-v1 price was 0.008 USDC at publication. Installing this workflow does not authorize spending.
4. Select relevant rows from `pages[].tables[].rows`. Retain page number, source URL, file fingerprint, and partial-coverage status. Verify totals and signs against the PDF, especially where text denotes accounting negatives. If settlement is ambiguous, use the documented recovery path or the client’s receipt status before another request.

AgentCore developers can use their existing Coinbase or Privy wallet connector and Agentic Market discovery with a task-specific spending cap. A conventional n8n flow can adapt the separate domain enrichment example for public-domain due diligence. [LRS live OpenAPI](https://api.lrsinteractive.co/openapi.json) · [Amazon Bedrock AgentCore payments](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/payments.html)
