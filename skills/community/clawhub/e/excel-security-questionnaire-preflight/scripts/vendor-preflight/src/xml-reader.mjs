import { XMLReader } from "../../third-party/xmldom/lib/sax.js";
import { XML_ENTITIES } from "../../third-party/xmldom/lib/entities.js";
import { ParseError } from "../../third-party/xmldom/lib/errors.js";

const XML_NS = "http://www.w3.org/XML/1998/namespace";
const XMLNS_NS = "http://www.w3.org/2000/xmlns/";
const malformed = () => { throw new ParseError("The workbook contains malformed XML."); };
const validCharacter = (code) =>
  code === 9 || code === 10 || code === 13 ||
  (code >= 0x20 && code <= 0xd7ff) ||
  (code >= 0xe000 && code <= 0xfffd) ||
  (code >= 0x10000 && code <= 0x10ffff);

// The MIT streaming reader feeds one bounded tree, without constructing a DOM.
// DTDs, custom entities, invalid XML characters and parser recovery are forbidden.
export function parseXmlTree(source, budget, maxNodes) {
  if (/<!DOCTYPE|<!ENTITY/i.test(source))
    throw Error("XML DTD and entity declarations are unsupported.");
  // XML forbids a literal CDATA terminator in character data, while allowing
  // the same decoded value via &gt;, and inside attributes/comments/PIs.
  for (const token of source.matchAll(/<!--[\s\S]*?-->|<!\[CDATA\[[\s\S]*?\]\]>|<\?[\s\S]*?\?>|<(?:[^"'<>]|"[^"]*"|'[^']*')*>|([^<]+)/g)) {
    if (token[1]?.includes("]]>")) malformed();
  }
  for (const character of source) {
    if (!validCharacter(character.codePointAt(0))) malformed();
  }
  for (const match of source.matchAll(/&#(x[0-9a-fA-F]+|[0-9]+);/g)) {
    const code = match[1][0] === "x"
      ? Number.parseInt(match[1].slice(1), 16) : Number.parseInt(match[1], 10);
    if (!validCharacter(code)) malformed();
  }
  const root = { name: "#document", attrs: {}, children: [], parts: [] };
  const stack = [root];
  const reader = new XMLReader();
  const builder = {
    mimeType: "application/xml", currentElement: null,
    doc: { documentElement: null, createTextNode: malformed, appendChild: malformed },
    startDocument() {},
    endDocument() {
      if (stack.length !== 1 || root.children.length !== 1) malformed();
    },
    startElement(namespace, localName, qualifiedName, attributes) {
      if (++budget.nodes > maxNodes || stack.length > 64)
        throw new ParseError("XML complexity exceeds the local checker limit.");
      if (stack.length === 1 && root.children.length) malformed();
      if (qualifiedName.includes(":") && !namespace) malformed();
      const attrs = Object.create(null);
      const expanded = new Set();
      for (let i = 0; i < attributes.length; i++) {
        const name = attributes.getQName(i);
        const uri = attributes.getURI(i);
        if (name.includes(":") && !uri) malformed();
        const key = String(uri || "") + "|" + attributes.getLocalName(i);
        if (expanded.has(key)) malformed();
        expanded.add(key);
        attrs[name] = attributes.getValue(i);
      }
      const node = {
        name: localName, namespace: namespace || "", attrs,
        tagName: qualifiedName, children: [], parts: [],
      };
      stack.at(-1).children.push(node);
      stack.at(-1).parts.push(node);
      stack.push(node);
      this.currentElement = node;
      this.doc.documentElement ??= node;
    },
    endElement(_namespace, _localName, qualifiedName) {
      if (stack.length <= 1 || stack.at(-1).tagName !== qualifiedName) malformed();
      stack.pop();
      this.currentElement = stack.length > 1 ? stack.at(-1) : null;
    },
    characters(value, start, length) {
      const text = value.slice(start, start + length);
      if (stack.length === 1 && /\S/.test(text)) malformed();
      stack.at(-1).parts.push(text);
    },
    startPrefixMapping(prefix, namespace) {
      if (prefix === "xmlns" || namespace === XMLNS_NS ||
          (prefix === "xml") !== (namespace === XML_NS) ||
          (prefix && !namespace)) malformed();
    },
    endPrefixMapping() {}, processingInstruction() {}, comment() {},
    startCDATA() {}, endCDATA() {},
    startDTD: malformed, endDTD: malformed,
  };
  reader.domBuilder = builder;
  reader.errorHandler = { warning: malformed, error: malformed, fatalError: malformed };
  reader.parse(source.replace(/\r\n?/g, "\n"), { xml: XML_NS }, XML_ENTITIES);
  return root;
}
