#!/usr/bin/env node
import { createRequire as __keygeoCreateRequire } from "node:module"; const require = __keygeoCreateRequire(import.meta.url);
var __getOwnPropNames = Object.getOwnPropertyNames;
var __esm = (fn, res, err) => function __init() {
  if (err) throw err[0];
  try {
    return fn && (res = (0, fn[__getOwnPropNames(fn)[0]])(fn = 0)), res;
  } catch (e) {
    throw err = [e], e;
  }
};

// ../../node_modules/parse5/dist/common/unicode.js
function isSurrogate(cp) {
  return cp >= 55296 && cp <= 57343;
}
function isSurrogatePair(cp) {
  return cp >= 56320 && cp <= 57343;
}
function getSurrogatePairCodePoint(cp1, cp2) {
  return (cp1 - 55296) * 1024 + 9216 + cp2;
}
function isControlCodePoint(cp) {
  return cp !== 32 && cp !== 10 && cp !== 13 && cp !== 9 && cp !== 12 && cp >= 1 && cp <= 31 || cp >= 127 && cp <= 159;
}
function isUndefinedCodePoint(cp) {
  return cp >= 64976 && cp <= 65007 || UNDEFINED_CODE_POINTS.has(cp);
}
var UNDEFINED_CODE_POINTS, REPLACEMENT_CHARACTER, CODE_POINTS, SEQUENCES;
var init_unicode = __esm({
  "../../node_modules/parse5/dist/common/unicode.js"() {
    UNDEFINED_CODE_POINTS = /* @__PURE__ */ new Set([
      65534,
      65535,
      131070,
      131071,
      196606,
      196607,
      262142,
      262143,
      327678,
      327679,
      393214,
      393215,
      458750,
      458751,
      524286,
      524287,
      589822,
      589823,
      655358,
      655359,
      720894,
      720895,
      786430,
      786431,
      851966,
      851967,
      917502,
      917503,
      983038,
      983039,
      1048574,
      1048575,
      1114110,
      1114111
    ]);
    REPLACEMENT_CHARACTER = "\uFFFD";
    (function(CODE_POINTS2) {
      CODE_POINTS2[CODE_POINTS2["EOF"] = -1] = "EOF";
      CODE_POINTS2[CODE_POINTS2["NULL"] = 0] = "NULL";
      CODE_POINTS2[CODE_POINTS2["TABULATION"] = 9] = "TABULATION";
      CODE_POINTS2[CODE_POINTS2["CARRIAGE_RETURN"] = 13] = "CARRIAGE_RETURN";
      CODE_POINTS2[CODE_POINTS2["LINE_FEED"] = 10] = "LINE_FEED";
      CODE_POINTS2[CODE_POINTS2["FORM_FEED"] = 12] = "FORM_FEED";
      CODE_POINTS2[CODE_POINTS2["SPACE"] = 32] = "SPACE";
      CODE_POINTS2[CODE_POINTS2["EXCLAMATION_MARK"] = 33] = "EXCLAMATION_MARK";
      CODE_POINTS2[CODE_POINTS2["QUOTATION_MARK"] = 34] = "QUOTATION_MARK";
      CODE_POINTS2[CODE_POINTS2["AMPERSAND"] = 38] = "AMPERSAND";
      CODE_POINTS2[CODE_POINTS2["APOSTROPHE"] = 39] = "APOSTROPHE";
      CODE_POINTS2[CODE_POINTS2["HYPHEN_MINUS"] = 45] = "HYPHEN_MINUS";
      CODE_POINTS2[CODE_POINTS2["SOLIDUS"] = 47] = "SOLIDUS";
      CODE_POINTS2[CODE_POINTS2["DIGIT_0"] = 48] = "DIGIT_0";
      CODE_POINTS2[CODE_POINTS2["DIGIT_9"] = 57] = "DIGIT_9";
      CODE_POINTS2[CODE_POINTS2["SEMICOLON"] = 59] = "SEMICOLON";
      CODE_POINTS2[CODE_POINTS2["LESS_THAN_SIGN"] = 60] = "LESS_THAN_SIGN";
      CODE_POINTS2[CODE_POINTS2["EQUALS_SIGN"] = 61] = "EQUALS_SIGN";
      CODE_POINTS2[CODE_POINTS2["GREATER_THAN_SIGN"] = 62] = "GREATER_THAN_SIGN";
      CODE_POINTS2[CODE_POINTS2["QUESTION_MARK"] = 63] = "QUESTION_MARK";
      CODE_POINTS2[CODE_POINTS2["LATIN_CAPITAL_A"] = 65] = "LATIN_CAPITAL_A";
      CODE_POINTS2[CODE_POINTS2["LATIN_CAPITAL_Z"] = 90] = "LATIN_CAPITAL_Z";
      CODE_POINTS2[CODE_POINTS2["RIGHT_SQUARE_BRACKET"] = 93] = "RIGHT_SQUARE_BRACKET";
      CODE_POINTS2[CODE_POINTS2["GRAVE_ACCENT"] = 96] = "GRAVE_ACCENT";
      CODE_POINTS2[CODE_POINTS2["LATIN_SMALL_A"] = 97] = "LATIN_SMALL_A";
      CODE_POINTS2[CODE_POINTS2["LATIN_SMALL_Z"] = 122] = "LATIN_SMALL_Z";
    })(CODE_POINTS || (CODE_POINTS = {}));
    SEQUENCES = {
      DASH_DASH: "--",
      CDATA_START: "[CDATA[",
      DOCTYPE: "doctype",
      SCRIPT: "script",
      PUBLIC: "public",
      SYSTEM: "system"
    };
  }
});

// ../../node_modules/parse5/dist/common/error-codes.js
var ERR;
var init_error_codes = __esm({
  "../../node_modules/parse5/dist/common/error-codes.js"() {
    (function(ERR2) {
      ERR2["controlCharacterInInputStream"] = "control-character-in-input-stream";
      ERR2["noncharacterInInputStream"] = "noncharacter-in-input-stream";
      ERR2["surrogateInInputStream"] = "surrogate-in-input-stream";
      ERR2["nonVoidHtmlElementStartTagWithTrailingSolidus"] = "non-void-html-element-start-tag-with-trailing-solidus";
      ERR2["endTagWithAttributes"] = "end-tag-with-attributes";
      ERR2["endTagWithTrailingSolidus"] = "end-tag-with-trailing-solidus";
      ERR2["unexpectedSolidusInTag"] = "unexpected-solidus-in-tag";
      ERR2["unexpectedNullCharacter"] = "unexpected-null-character";
      ERR2["unexpectedQuestionMarkInsteadOfTagName"] = "unexpected-question-mark-instead-of-tag-name";
      ERR2["invalidFirstCharacterOfTagName"] = "invalid-first-character-of-tag-name";
      ERR2["unexpectedEqualsSignBeforeAttributeName"] = "unexpected-equals-sign-before-attribute-name";
      ERR2["missingEndTagName"] = "missing-end-tag-name";
      ERR2["unexpectedCharacterInAttributeName"] = "unexpected-character-in-attribute-name";
      ERR2["unknownNamedCharacterReference"] = "unknown-named-character-reference";
      ERR2["missingSemicolonAfterCharacterReference"] = "missing-semicolon-after-character-reference";
      ERR2["unexpectedCharacterAfterDoctypeSystemIdentifier"] = "unexpected-character-after-doctype-system-identifier";
      ERR2["unexpectedCharacterInUnquotedAttributeValue"] = "unexpected-character-in-unquoted-attribute-value";
      ERR2["eofBeforeTagName"] = "eof-before-tag-name";
      ERR2["eofInTag"] = "eof-in-tag";
      ERR2["missingAttributeValue"] = "missing-attribute-value";
      ERR2["missingWhitespaceBetweenAttributes"] = "missing-whitespace-between-attributes";
      ERR2["missingWhitespaceAfterDoctypePublicKeyword"] = "missing-whitespace-after-doctype-public-keyword";
      ERR2["missingWhitespaceBetweenDoctypePublicAndSystemIdentifiers"] = "missing-whitespace-between-doctype-public-and-system-identifiers";
      ERR2["missingWhitespaceAfterDoctypeSystemKeyword"] = "missing-whitespace-after-doctype-system-keyword";
      ERR2["missingQuoteBeforeDoctypePublicIdentifier"] = "missing-quote-before-doctype-public-identifier";
      ERR2["missingQuoteBeforeDoctypeSystemIdentifier"] = "missing-quote-before-doctype-system-identifier";
      ERR2["missingDoctypePublicIdentifier"] = "missing-doctype-public-identifier";
      ERR2["missingDoctypeSystemIdentifier"] = "missing-doctype-system-identifier";
      ERR2["abruptDoctypePublicIdentifier"] = "abrupt-doctype-public-identifier";
      ERR2["abruptDoctypeSystemIdentifier"] = "abrupt-doctype-system-identifier";
      ERR2["cdataInHtmlContent"] = "cdata-in-html-content";
      ERR2["incorrectlyOpenedComment"] = "incorrectly-opened-comment";
      ERR2["eofInScriptHtmlCommentLikeText"] = "eof-in-script-html-comment-like-text";
      ERR2["eofInDoctype"] = "eof-in-doctype";
      ERR2["nestedComment"] = "nested-comment";
      ERR2["abruptClosingOfEmptyComment"] = "abrupt-closing-of-empty-comment";
      ERR2["eofInComment"] = "eof-in-comment";
      ERR2["incorrectlyClosedComment"] = "incorrectly-closed-comment";
      ERR2["eofInCdata"] = "eof-in-cdata";
      ERR2["absenceOfDigitsInNumericCharacterReference"] = "absence-of-digits-in-numeric-character-reference";
      ERR2["nullCharacterReference"] = "null-character-reference";
      ERR2["surrogateCharacterReference"] = "surrogate-character-reference";
      ERR2["characterReferenceOutsideUnicodeRange"] = "character-reference-outside-unicode-range";
      ERR2["controlCharacterReference"] = "control-character-reference";
      ERR2["noncharacterCharacterReference"] = "noncharacter-character-reference";
      ERR2["missingWhitespaceBeforeDoctypeName"] = "missing-whitespace-before-doctype-name";
      ERR2["missingDoctypeName"] = "missing-doctype-name";
      ERR2["invalidCharacterSequenceAfterDoctypeName"] = "invalid-character-sequence-after-doctype-name";
      ERR2["duplicateAttribute"] = "duplicate-attribute";
      ERR2["nonConformingDoctype"] = "non-conforming-doctype";
      ERR2["missingDoctype"] = "missing-doctype";
      ERR2["misplacedDoctype"] = "misplaced-doctype";
      ERR2["endTagWithoutMatchingOpenElement"] = "end-tag-without-matching-open-element";
      ERR2["closingOfElementWithOpenChildElements"] = "closing-of-element-with-open-child-elements";
      ERR2["disallowedContentInNoscriptInHead"] = "disallowed-content-in-noscript-in-head";
      ERR2["openElementsLeftAfterEof"] = "open-elements-left-after-eof";
      ERR2["abandonedHeadElementChild"] = "abandoned-head-element-child";
      ERR2["misplacedStartTagForHeadElement"] = "misplaced-start-tag-for-head-element";
      ERR2["nestedNoscriptInHead"] = "nested-noscript-in-head";
      ERR2["eofInElementThatCanContainOnlyText"] = "eof-in-element-that-can-contain-only-text";
    })(ERR || (ERR = {}));
  }
});

// ../../node_modules/parse5/dist/tokenizer/preprocessor.js
var DEFAULT_BUFFER_WATERLINE, Preprocessor;
var init_preprocessor = __esm({
  "../../node_modules/parse5/dist/tokenizer/preprocessor.js"() {
    init_unicode();
    init_error_codes();
    DEFAULT_BUFFER_WATERLINE = 1 << 16;
    Preprocessor = class {
      constructor(handler) {
        this.handler = handler;
        this.html = "";
        this.pos = -1;
        this.lastGapPos = -2;
        this.gapStack = [];
        this.skipNextNewLine = false;
        this.lastChunkWritten = false;
        this.endOfChunkHit = false;
        this.bufferWaterline = DEFAULT_BUFFER_WATERLINE;
        this.isEol = false;
        this.lineStartPos = 0;
        this.droppedBufferSize = 0;
        this.line = 1;
        this.lastErrOffset = -1;
      }
      /** The column on the current line. If we just saw a gap (eg. a surrogate pair), return the index before. */
      get col() {
        return this.pos - this.lineStartPos + Number(this.lastGapPos !== this.pos);
      }
      get offset() {
        return this.droppedBufferSize + this.pos;
      }
      getError(code, cpOffset) {
        const { line, col, offset } = this;
        const startCol = col + cpOffset;
        const startOffset = offset + cpOffset;
        return {
          code,
          startLine: line,
          endLine: line,
          startCol,
          endCol: startCol,
          startOffset,
          endOffset: startOffset
        };
      }
      _err(code) {
        if (this.handler.onParseError && this.lastErrOffset !== this.offset) {
          this.lastErrOffset = this.offset;
          this.handler.onParseError(this.getError(code, 0));
        }
      }
      _addGap() {
        this.gapStack.push(this.lastGapPos);
        this.lastGapPos = this.pos;
      }
      _processSurrogate(cp) {
        if (this.pos !== this.html.length - 1) {
          const nextCp = this.html.charCodeAt(this.pos + 1);
          if (isSurrogatePair(nextCp)) {
            this.pos++;
            this._addGap();
            return getSurrogatePairCodePoint(cp, nextCp);
          }
        } else if (!this.lastChunkWritten) {
          this.endOfChunkHit = true;
          return CODE_POINTS.EOF;
        }
        this._err(ERR.surrogateInInputStream);
        return cp;
      }
      willDropParsedChunk() {
        return this.pos > this.bufferWaterline;
      }
      dropParsedChunk() {
        if (this.willDropParsedChunk()) {
          this.html = this.html.substring(this.pos);
          this.lineStartPos -= this.pos;
          this.droppedBufferSize += this.pos;
          this.pos = 0;
          this.lastGapPos = -2;
          this.gapStack.length = 0;
        }
      }
      write(chunk, isLastChunk) {
        if (this.html.length > 0) {
          this.html += chunk;
        } else {
          this.html = chunk;
        }
        this.endOfChunkHit = false;
        this.lastChunkWritten = isLastChunk;
      }
      insertHtmlAtCurrentPos(chunk) {
        this.html = this.html.substring(0, this.pos + 1) + chunk + this.html.substring(this.pos + 1);
        this.endOfChunkHit = false;
      }
      startsWith(pattern, caseSensitive) {
        if (this.pos + pattern.length > this.html.length) {
          this.endOfChunkHit = !this.lastChunkWritten;
          return false;
        }
        if (caseSensitive) {
          return this.html.startsWith(pattern, this.pos);
        }
        for (let i = 0; i < pattern.length; i++) {
          const cp = this.html.charCodeAt(this.pos + i) | 32;
          if (cp !== pattern.charCodeAt(i)) {
            return false;
          }
        }
        return true;
      }
      peek(offset) {
        const pos = this.pos + offset;
        if (pos >= this.html.length) {
          this.endOfChunkHit = !this.lastChunkWritten;
          return CODE_POINTS.EOF;
        }
        const code = this.html.charCodeAt(pos);
        return code === CODE_POINTS.CARRIAGE_RETURN ? CODE_POINTS.LINE_FEED : code;
      }
      advance() {
        this.pos++;
        if (this.isEol) {
          this.isEol = false;
          this.line++;
          this.lineStartPos = this.pos;
        }
        if (this.pos >= this.html.length) {
          this.endOfChunkHit = !this.lastChunkWritten;
          return CODE_POINTS.EOF;
        }
        let cp = this.html.charCodeAt(this.pos);
        if (cp === CODE_POINTS.CARRIAGE_RETURN) {
          this.isEol = true;
          this.skipNextNewLine = true;
          return CODE_POINTS.LINE_FEED;
        }
        if (cp === CODE_POINTS.LINE_FEED) {
          this.isEol = true;
          if (this.skipNextNewLine) {
            this.line--;
            this.skipNextNewLine = false;
            this._addGap();
            return this.advance();
          }
        }
        this.skipNextNewLine = false;
        if (isSurrogate(cp)) {
          cp = this._processSurrogate(cp);
        }
        const isCommonValidRange = this.handler.onParseError === null || cp > 31 && cp < 127 || cp === CODE_POINTS.LINE_FEED || cp === CODE_POINTS.CARRIAGE_RETURN || cp > 159 && cp < 64976;
        if (!isCommonValidRange) {
          this._checkForProblematicCharacters(cp);
        }
        return cp;
      }
      _checkForProblematicCharacters(cp) {
        if (isControlCodePoint(cp)) {
          this._err(ERR.controlCharacterInInputStream);
        } else if (isUndefinedCodePoint(cp)) {
          this._err(ERR.noncharacterInInputStream);
        }
      }
      retreat(count) {
        this.pos -= count;
        while (this.pos < this.lastGapPos) {
          this.lastGapPos = this.gapStack.pop();
          this.pos--;
        }
        this.isEol = false;
      }
    };
  }
});

// ../../node_modules/parse5/dist/common/token.js
function getTokenAttr(token, attrName) {
  for (let i = token.attrs.length - 1; i >= 0; i--) {
    if (token.attrs[i].name === attrName) {
      return token.attrs[i].value;
    }
  }
  return null;
}
var TokenType;
var init_token = __esm({
  "../../node_modules/parse5/dist/common/token.js"() {
    (function(TokenType2) {
      TokenType2[TokenType2["CHARACTER"] = 0] = "CHARACTER";
      TokenType2[TokenType2["NULL_CHARACTER"] = 1] = "NULL_CHARACTER";
      TokenType2[TokenType2["WHITESPACE_CHARACTER"] = 2] = "WHITESPACE_CHARACTER";
      TokenType2[TokenType2["START_TAG"] = 3] = "START_TAG";
      TokenType2[TokenType2["END_TAG"] = 4] = "END_TAG";
      TokenType2[TokenType2["COMMENT"] = 5] = "COMMENT";
      TokenType2[TokenType2["DOCTYPE"] = 6] = "DOCTYPE";
      TokenType2[TokenType2["EOF"] = 7] = "EOF";
      TokenType2[TokenType2["HIBERNATION"] = 8] = "HIBERNATION";
    })(TokenType || (TokenType = {}));
  }
});

// ../../node_modules/entities/dist/decode-codepoint.js
function replaceCodePoint(codePoint) {
  if (codePoint >= 55296 && codePoint <= 57343 || codePoint > 1114111) {
    return 65533;
  }
  return decodeMap.get(codePoint) ?? codePoint;
}
var decodeMap;
var init_decode_codepoint = __esm({
  "../../node_modules/entities/dist/decode-codepoint.js"() {
    decodeMap = /* @__PURE__ */ new Map([
      [0, 65533],
      // C1 Unicode control character reference replacements
      [128, 8364],
      [130, 8218],
      [131, 402],
      [132, 8222],
      [133, 8230],
      [134, 8224],
      [135, 8225],
      [136, 710],
      [137, 8240],
      [138, 352],
      [139, 8249],
      [140, 338],
      [142, 381],
      [145, 8216],
      [146, 8217],
      [147, 8220],
      [148, 8221],
      [149, 8226],
      [150, 8211],
      [151, 8212],
      [152, 732],
      [153, 8482],
      [154, 353],
      [155, 8250],
      [156, 339],
      [158, 382],
      [159, 376]
    ]);
  }
});

// ../../node_modules/entities/dist/internal/decode-shared.js
function decodeBase64(input) {
  const binary = atob(input);
  const evenLength = binary.length & ~1;
  const out = new Uint16Array(evenLength / 2);
  for (let index = 0, outIndex = 0; index < evenLength; index += 2) {
    const lo = binary.charCodeAt(index);
    const hi = binary.charCodeAt(index + 1);
    out[outIndex++] = lo | hi << 8;
  }
  return out;
}
var init_decode_shared = __esm({
  "../../node_modules/entities/dist/internal/decode-shared.js"() {
  }
});

// ../../node_modules/entities/dist/generated/decode-data-html.js
var htmlDecodeTree;
var init_decode_data_html = __esm({
  "../../node_modules/entities/dist/generated/decode-data-html.js"() {
    init_decode_shared();
    htmlDecodeTree = /* @__PURE__ */ decodeBase64("QR08ALkAAgH6AYsDNQR2BO0EPgXZBQEGLAbdBxMISQrvCmQLfQurDKQNLw4fD4YPpA+6D/IPAAAAAAAAAAAAAAAAKhBMEY8TmxUWF2EYLBkxGuAa3RsJHDscWR8YIC8jSCSIJcMl6ie3Ku8rEC0CLjoupS7kLgAIRU1hYmNmZ2xtbm9wcnN0dVQAWgBeAGUAaQBzAHcAfgCBAIQAhwCSAJoAoACsALMAbABpAGcAO4DGAMZAUAA7gCYAJkBjAHUAdABlADuAwQDBQHIiZXZlAAJhAAFpeW0AcgByAGMAO4DCAMJAEGRyAADgNdgE3XIAYQB2AGUAO4DAAMBA8CFoYZFj4SFjcgBhZAAAoFMqAAFncIsAjgBvAG4ABGFmAADgNdg43fAlbHlGdW5jdGlvbgCgYSBpAG4AZwA7gMUAxUAAAWNzpACoAHIAAOA12Jzc6SFnbgCgVCJpAGwAZABlADuAwwDDQG0AbAA7gMQAxEAABGFjZWZvcnN1xQDYANoA7QDxAPYA+QD8AAABY3LJAM8AayNzbGFzaAAAoBYidgHTANUAAKDnKmUAZAAAoAYjeQARZIABY3J0AOAA5QDrAGEidXNlAACgNSLuI291bGxpcwCgLCFhAJJjcgAA4DXYBd1wAGYAAOA12Dnd5SF2ZdhiYwDyAOoAbSJwZXEAAKBOIgAHSE9hY2RlZmhpbG9yc3UXARoBHwE6AVIBVQFiAWQBZgGCAakB6QHtAfIBYwB5ACdkUABZADuAqQCpQIABY3B5ACUBKAE1AfUhdGUGYWmg0iJ0KGFsRGlmZmVyZW50aWFsRAAAoEUhbCJleXMAAKAtIQACYWVpb0EBRAFKAU0B8iFvbgxhZABpAGwAO4DHAMdAcgBjAAhhbiJpbnQAAKAwIm8AdAAKYQABZG5ZAV0BaSJsbGEAuGB0I2VyRG90ALdg8gA5AWkAp2NyImNsZQAAAkRNUFRwAXQBeQF9AW8AdAAAoJkiaSJudXMAAKCWIuwhdXMAoJUiaSJtZXMAAKCXIm8AAAFjc4cBlAFrKndpc2VDb250b3VySW50ZWdyYWwAAKAyImUjQ3VybHkAAAFEUZwBpAFvJXVibGVRdW90ZQAAoB0gdSJvdGUAAKAZIAACbG5wdbABtgHNAdgBbwBuAGWgNyIAoHQqgAFnaXQAvAHBAcUB8iJ1ZW50AKBhIm4AdAAAoC8i7yV1ckludGVncmFsAKAuIgABZnLRAdMBAKACIe8iZHVjdACgECJuLnRlckNsb2Nrd2lzZUNvbnRvdXJJbnRlZ3JhbAAAoDMi7yFzcwCgLypjAHIAAOA12J7ccABDoNMiYQBwAACgTSKABURKU1phY2VmaW9zAAsCEgIVAhgCGwIsAjQCOQI9AnMCfwNvoEUh9CJyYWhkAKARKWMAeQACZGMAeQAFZGMAeQAPZIABZ3JzACECJQIoAuchZXIAoCEgcgAAoKEhaAB2AACg5CoAAWF5MAIzAvIhb24OYRRkbAB0oAciYQCUY3IAAOA12AfdAAFhZkECawIAAWNtRQJnAvIjaXRpY2FsAAJBREdUUAJUAl8CYwJjInV0ZQC0YG8AdAFZAloC2WJiJGxlQWN1dGUA3WJyImF2ZQBgYGkibGRlANxi7yFuZACgxCJmJWVyZW50aWFsRAAAoEYhcAR9AgAAAAAAAIECjgIAABoDZgAA4DXYO91EoagAhQKJAm8AdAAAoNwgcSJ1YWwAAKBQIuIhbGUAA0NETFJVVpkCqAK1Au8C/wIRA28AbgB0AG8AdQByAEkAbgB0AGUAZwByAGEA7ADEAW8AdAKvAgAAAACwAqhgbiNBcnJvdwAAoNMhAAFlb7kC0AJmAHQAgAFBUlQAwQLGAs0CciJyb3cAAKDQIekkZ2h0QXJyb3cAoNQhZQDlACsCbgBnAAABTFLWAugC5SFmdAABQVLcAuECciJyb3cAAKD4J+kkZ2h0QXJyb3cAoPon6SRnaHRBcnJvdwCg+SdpImdodAAAAUFU9gL7AnIicm93AACg0iFlAGUAAKCoInAAQQIGAwAAAAALA3Iicm93AACg0SFvJHduQXJyb3cAAKDVIWUlcnRpY2FsQmFyAACgJSJuAAADQUJMUlRhJAM2AzoDWgNxA3oDciJyb3cAAKGTIUJVLAMwA2EAcgAAoBMpcCNBcnJvdwAAoPUhciJldmUAEWPlIWZ00gJDAwAASwMAAFIDaSVnaHRWZWN0b3IAAKBQKWUkZVZlY3RvcgAAoF4p5SJjdG9yQqC9IWEAcgAAoFYpaSJnaHQA1AFiAwAAaQNlJGVWZWN0b3IAAKBfKeUiY3RvckKgwSFhAHIAAKBXKWUAZQBBoKQiciJyb3cAAKCnIXIAcgBvAPcAtAIAAWN0gwOHA3IAAOA12J/c8iFvaxBhAAhOVGFjZGZnbG1vcHFzdHV4owOlA6kDsAO/A8IDxgPNA9ID8gP9AwEEFAQeBCAEJQRHAEphSAA7gNAA0EBjAHUAdABlADuAyQDJQIABYWl5ALYDuQO+A/Ihb24aYXIAYwA7gMoAykAtZG8AdAAWYXIAAOA12AjdcgBhAHYAZQA7gMgAyEDlIm1lbnQAoAgiAAFhcNYD2QNjAHIAEmF0AHkAUwLhAwAAAADpA20lYWxsU3F1YXJlAACg+yVlJ3J5U21hbGxTcXVhcmUAAKCrJQABZ3D2A/kDbwBuABhhZgAA4DXYPN3zImlsb26VY3UAAAFhaQYEDgRsAFSgdSppImxkZQAAoEIi7CNpYnJpdW0AoMwhAAFjaRgEGwRyAACgMCFtAACgcyphAJdjbQBsADuAywDLQAABaXApBC0E8yF0cwCgAyLvJG5lbnRpYWxFAKBHIYACY2Zpb3MAPQQ/BEMEXQRyBHkAJGRyAADgNdgJ3WwibGVkAFMCTAQAAAAAVARtJWFsbFNxdWFyZQAAoPwlZSdyeVNtYWxsU3F1YXJlAACgqiVwA2UEAABpBAAAAABtBGYAAOA12D3dwSFsbACgACLyI2llcnRyZgCgMSFjAPIAcQQABkpUYWJjZGZnb3JzdIgEiwSOBJMElwSkBKcEqwStBLIE5QTqBGMAeQADZDuAPgA+QO0hbWFkoJMD3GNyImV2ZQAeYYABZWl5AJ0EoASjBOQhaWwiYXIAYwAcYRNkbwB0ACBhcgAA4DXYCt0AoNkicABmAADgNdg+3eUiYXRlcgADRUZHTFNUvwTIBM8E1QTZBOAEcSJ1YWwATKBlIuUhc3MAoNsidSRsbEVxdWFsAACgZyJyI2VhdGVyAACgoirlIXNzAKB3IuwkYW50RXF1YWwAoH4qaSJsZGUAAKBzImMAcgAA4DXYotwAoGsiAARBYWNmaW9zdfkE/QQFBQgFCwUTBSIFKwVSIkRjeQAqZAABY3QBBQQFZQBrAMdiXmDpIXJjJGFyAACgDCFsJWJlcnRTcGFjZQAAoAsh8AEYBQAAGwVmAACgDSHpJXpvbnRhbExpbmUAoAAlAAFjdCYFKAXyABIF8iFvayZhbQBwAEQBMQU5BW8AdwBuAEgAdQBtAPAAAAFxInVhbAAAoE8iAAdFSk9hY2RmZ21ub3N0dVMFVgVZBVwFYwVtBXAFcwV6BZAFtgXFBckFzQVjAHkAFWTsIWlnMmFjAHkAAWRjAHUAdABlADuAzQDNQAABaXlnBWwFcgBjADuAzgDOQBhkbwB0ADBhcgAAoBEhcgBhAHYAZQA7gMwAzEAAoREhYXB/BYsFAAFjZ4MFhQVyACphaSNuYXJ5SQAAoEghbABpAGUA8wD6AvQBlQUAAKUFZaAsIgABZ3KaBZ4F8iFhbACgKyLzI2VjdGlvbgCgwiJpI3NpYmxlAAABQ1SsBbEFbyJtbWEAAKBjIGkibWVzAACgYiCAAWdwdAC8Bb8FwwVvAG4ALmFmAADgNdhA3WEAmWNjAHIAAKAQIWkibGRlAChh6wHSBQAA1QVjAHkABmRsADuAzwDPQIACY2Zvc3UA4QXpBe0F8gX9BQABaXnlBegFcgBjADRhGWRyAADgNdgN3XAAZgAA4DXYQd3jAfcFAAD7BXIAAOA12KXc8iFjeQhk6yFjeQRkgANISmFjZm9zAAwGDwYSBhUGHQYhBiYGYwB5ACVkYwB5AAxk8CFwYZpjAAFleRkGHAbkIWlsNmEaZHIAAOA12A7dcABmAADgNdhC3WMAcgAA4DXYptyABUpUYWNlZmxtb3N0AD0GQAZDBl4GawZkB2gHcAd0B80H2gdjAHkACWQ7gDwAPECAAmNtbnByAEwGTwZSBlUGWwb1IXRlOWHiIWRhm2NnAACg6ifsI2FjZXRyZgCgEiFyAACgniGAAWFleQBkBmcGagbyIW9uPWHkIWlsO2EbZAABZnNvBjQHdAAABUFDREZSVFVWYXKABp4GpAbGBssG3AYDByEHwQIqBwABbnKEBowGZyVsZUJyYWNrZXQAAKDoJ/Ihb3cAoZAhQlKTBpcGYQByAACg5CHpJGdodEFycm93AKDGIWUjaWxpbmcAAKAII28A9QGqBgAAsgZiJWxlQnJhY2tldAAAoOYnbgDUAbcGAAC+BmUkZVZlY3RvcgAAoGEp5SJjdG9yQqDDIWEAcgAAoFkpbCJvb3IAAKAKI2kiZ2h0AAABQVbSBtcGciJyb3cAAKCUIeUiY3RvcgCgTikAAWVy4AbwBmUAAKGjIkFW5gbrBnIicm93AACgpCHlImN0b3IAoFopaSNhbmdsZQBCorIi+wYAAAAA/wZhAHIAAKDPKXEidWFsAACgtCJwAIABRFRWAAoHEQcYB+8kd25WZWN0b3IAoFEpZSRlVmVjdG9yAACgYCnlImN0b3JCoL8hYQByAACgWCnlImN0b3JCoLwhYQByAACgUilpAGcAaAB0AGEAcgByAG8A9wDMAnMAAANFRkdMU1Q/B0cHTgdUB1gHXwfxJXVhbEdyZWF0ZXIAoNoidSRsbEVxdWFsAACgZiJyI2VhdGVyAACgdiLlIXNzAKChKuwkYW50RXF1YWwAoH0qaSJsZGUAAKByInIAAOA12A/dZaDYIuYjdGFycm93AKDaIWkiZG90AD9hgAFucHcAege1B7kHZwAAAkxSbHKCB5QHmwerB+UhZnQAAUFSiAeNB3Iicm93AACg9SfpJGdodEFycm93AKD3J+kkZ2h0QXJyb3cAoPYn5SFmdAABYXLcAqEHaQBnAGgAdABhAHIAcgBvAPcA5wJpAGcAaAB0AGEAcgByAG8A9wDuAmYAAOA12EPdZQByAAABTFK/B8YHZSRmdEFycm93AACgmSHpJGdodEFycm93AKCYIYABY2h0ANMH1QfXB/IAWgYAoLAh8iFva0FhAKBqIgAEYWNlZmlvc3XpB+wH7gf/BwMICQgOCBEIcAAAoAUpeQAcZAABZGzyB/kHaSR1bVNwYWNlAACgXyBsI2ludHJmAACgMyFyAADgNdgQ3e4jdXNQbHVzAKATInAAZgAA4DXYRN1jAPIA/gecY4AESmFjZWZvc3R1ACEIJAgoCDUIgQiFCDsKQApHCmMAeQAKZGMidXRlAENhgAFhZXkALggxCDQI8iFvbkdh5CFpbEVhHWSAAWdzdwA7CGEIfQjhInRpdmWAAU1UVgBECEwIWQhlJWRpdW1TcGFjZQAAoAsgaABpAAABY25SCFMIawBTAHAAYQBjAOUASwhlAHIAeQBUAGgAaQDuAFQI9CFlZAABR0xnCHUIcgBlAGEAdABlAHIARwByAGUAYQB0AGUA8gDrBGUAcwBzAEwAZQBzAPMA2wdMImluZQAKYHIAAOA12BHdAAJCbnB0jAiRCJkInAhyImVhawAAoGAgwiZyZWFraW5nU3BhY2WgYGYAAKAVIUOq7CqzCMIIzQgAAOcIGwkAAAAAAAAtCQAAbwkAAIcJAACdCcAJGQoAADQKAAFvdbYIvAjuI2dydWVudACgYiJwIkNhcAAAoG0ibyh1YmxlVmVydGljYWxCYXIAAKAmIoABbHF4ANII1wjhCOUibWVudACgCSL1IWFsVKBgImkibGRlAADgQiI4A2kic3RzAACgBCJyI2VhdGVyAACjbyJFRkdMU1T1CPoIAgkJCQ0JFQlxInVhbAAAoHEidSRsbEVxdWFsAADgZyI4A3IjZWF0ZXIAAOBrIjgD5SFzcwCgeSLsJGFudEVxdWFsAOB+KjgDaSJsZGUAAKB1IvUhbXBEASAJJwnvI3duSHVtcADgTiI4A3EidWFsAADgTyI4A2UAAAFmczEJRgn0JFRyaWFuZ2xlQqLqIj0JAAAAAEIJYQByAADgzyk4A3EidWFsAACg7CJzAICibiJFR0xTVABRCVYJXAlhCWkJcSJ1YWwAAKBwInIjZWF0ZXIAAKB4IuUhc3MA4GoiOAPsJGFudEVxdWFsAOB9KjgDaSJsZGUAAKB0IuUic3RlZAABR0x1CX8J8iZlYXRlckdyZWF0ZXIA4KIqOAPlI3NzTGVzcwDgoSo4A/IjZWNlZGVzAKGAIkVTjwmVCXEidWFsAADgryo4A+wkYW50RXF1YWwAoOAiAAFlaaAJqQl2JmVyc2VFbGVtZW50AACgDCLnJWh0VHJpYW5nbGVCousitgkAAAAAuwlhAHIAAODQKTgDcSJ1YWwAAKDtIgABcXXDCeAJdSNhcmVTdQAAAWJwywnVCfMhZXRF4I8iOANxInVhbAAAoOIi5SJyc2V0ReCQIjgDcSJ1YWwAAKDjIoABYmNwAOYJ8AkNCvMhZXRF4IIi0iBxInVhbAAAoIgi4yJlZWRzgKGBIkVTVAD6CQAKBwpxInVhbAAA4LAqOAPsJGFudEVxdWFsAKDhImkibGRlAADgfyI4A+UicnNldEXggyLSIHEidWFsAACgiSJpImxkZQCAoUEiRUZUACIKJwouCnEidWFsAACgRCJ1JGxsRXF1YWwAAKBHImkibGRlAACgSSJlJXJ0aWNhbEJhcgAAoCQiYwByAADgNdip3GkAbABkAGUAO4DRANFAnWMAB0VhY2RmZ21vcHJzdHV2XgphCmgKcgp2CnoKgQqRCpYKqwqtCrsKyArNCuwhaWdSYWMAdQB0AGUAO4DTANNAAAFpeWwKcQpyAGMAO4DUANRAHmRiImxhYwBQYXIAAOA12BLdcgBhAHYAZQA7gNIA0kCAAWFlaQCHCooKjQpjAHIATGFnAGEAqWNjInJvbgCfY3AAZgAA4DXYRt3lI25DdXJseQABRFGeCqYKbyV1YmxlUXVvdGUAAKAcIHUib3RlAACgGCAAoFQqAAFjbLEKtQpyAADgNdiq3GEAcwBoADuA2ADYQGkAbAHACsUKZABlADuA1QDVQGUAcwAAoDcqbQBsADuA1gDWQGUAcgAAAUJQ0wrmCgABYXLXCtoKcgAAoD4gYQBjAAABZWvgCuIKAKDeI2UAdAAAoLQjYSVyZW50aGVzaXMAAKDcI4AEYWNmaGlsb3JzAP0KAwsFCwkLCwsMCxELIwtaC3IjdGlhbEQAAKACInkAH2RyAADgNdgT3WkApmOgY/Ujc01pbnVzsWAAAWlwFQsgC24AYwBhAHIAZQBwAGwAYQBuAOUACgVmAACgGSGAobsqZWlvACoLRQtJC+MiZWRlc4CheiJFU1QANAs5C0ALcSJ1YWwAAKCvKuwkYW50RXF1YWwAoHwiaSJsZGUAAKB+Im0AZQAAoDMgAAFkcE0LUQv1IWN0AKAPIm8jcnRpb24AYaA3ImwAAKAdIgABY2leC2ILcgAA4DXYq9yoYwACVWZvc2oLbwtzC3cLTwBUADuAIgAiQHIAAOA12BTdcABmAACgGiFjAHIAAOA12KzcAAZCRWFjZWZoaW9yc3WPC5MLlwupC7YL2AvbC90LhQyTDJoMowzhIXJyAKAQKUcAO4CuAK5AgAFjbnIAnQugC6ML9SF0ZVRhZwAAoOsncgB0oKAhbAAAoBYpgAFhZXkArwuyC7UL8iFvblhh5CFpbFZhIGR2oBwhZSJyc2UAAAFFVb8LzwsAAWxxwwvIC+UibWVudACgCyL1JGlsaWJyaXVtAKDLIXAmRXF1aWxpYnJpdW0AAKBvKXIAAKAcIW8AoWPnIWh0AARBQ0RGVFVWYewLCgwQDDIMNwxeDHwM9gIAAW5y8Av4C2clbGVCcmFja2V0AACg6SfyIW93AKGSIUJM/wsDDGEAcgAAoOUhZSRmdEFycm93AACgxCFlI2lsaW5nAACgCSNvAPUBFgwAAB4MYiVsZUJyYWNrZXQAAKDnJ24A1AEjDAAAKgxlJGVWZWN0b3IAAKBdKeUiY3RvckKgwiFhAHIAAKBVKWwib29yAACgCyMAAWVyOwxLDGUAAKGiIkFWQQxGDHIicm93AACgpiHlImN0b3IAoFspaSNhbmdsZQBCorMiVgwAAAAAWgxhAHIAAKDQKXEidWFsAACgtSJwAIABRFRWAGUMbAxzDO8kd25WZWN0b3IAoE8pZSRlVmVjdG9yAACgXCnlImN0b3JCoL4hYQByAACgVCnlImN0b3JCoMAhYQByAACgUykAAXB1iQyMDGYAAKAdIe4kZEltcGxpZXMAoHAp6SRnaHRhcnJvdwCg2yEAAWNongyhDHIAAKAbIQCgsSHsJGVEZWxheWVkAKD0KYAGSE9hY2ZoaW1vcXN0dQC/DMgMzAzQDOIM5gwKDQ0NFA0ZDU8NVA1YDQABQ2PDDMYMyCFjeSlkeQAoZEYiVGN5ACxkYyJ1dGUAWmEAorwqYWVpedgM2wzeDOEM8iFvbmBh5CFpbF5hcgBjAFxhIWRyAADgNdgW3e8hcnQAAkRMUlXvDPYM/QwEDW8kd25BcnJvdwAAoJMhZSRmdEFycm93AACgkCHpJGdodEFycm93AKCSIXAjQXJyb3cAAKCRIechbWGjY+EkbGxDaXJjbGUAoBgicABmAADgNdhK3XICHw0AAAAAIg10AACgGiLhIXJlgKGhJUlTVQAqDTINSg3uJXRlcnNlY3Rpb24AoJMidQAAAWJwNw1ADfMhZXRFoI8icSJ1YWwAAKCRIuUicnNldEWgkCJxInVhbAAAoJIibiJpb24AAKCUImMAcgAA4DXYrtxhAHIAAKDGIgACYmNtcF8Nag2ODZANc6DQImUAdABFoNAicSJ1YWwAAKCGIgABY2huDYkNZSJlZHMAgKF7IkVTVAB4DX0NhA1xInVhbAAAoLAq7CRhbnRFcXVhbACgfSJpImxkZQAAoH8iVABoAGEA9ADHCwCgESIAodEiZXOVDZ8NciJzZXQARaCDInEidWFsAACghyJlAHQAAKDRIoAFSFJTYWNmaGlvcnMAtQ27Db8NyA3ODdsN3w3+DRgOHQ4jDk8AUgBOADuA3gDeQMEhREUAoCIhAAFIY8MNxg1jAHkAC2R5ACZkAAFidcwNzQ0JYKRjgAFhZXkA1A3XDdoN8iFvbmRh5CFpbGJhImRyAADgNdgX3QABZWnjDe4N8gHoDQAA7Q3lImZvcmUAoDQiYQCYYwABY27yDfkNayNTcGFjZQAA4F8gCiDTInBhY2UAoAkg7CFkZYChPCJFRlQABw4MDhMOcSJ1YWwAAKBDInUkbGxFcXVhbAAAoEUiaSJsZGUAAKBIInAAZgAA4DXYS93pI3BsZURvdACg2yAAAWN0Jw4rDnIAAOA12K/c8iFva2Zh4QpFDlYOYA5qDgAAbg5yDgAAAAAAAAAAAAB5DnwOqA6zDgAADg8RDxYPGg8AAWNySA5ODnUAdABlADuA2gDaQHIAb6CfIeMhaXIAoEkpcgDjAVsOAABdDnkADmR2AGUAbGEAAWl5Yw5oDnIAYwA7gNsA20AjZGIibGFjAHBhcgAA4DXYGN1yAGEAdgBlADuA2QDZQOEhY3JqYQABZGl/Dp8OZQByAAABQlCFDpcOAAFhcokOiw5yAF9gYQBjAAABZWuRDpMOAKDfI2UAdAAAoLUjYSVyZW50aGVzaXMAAKDdI28AbgBQoMMi7CF1cwCgjiIAAWdwqw6uDm8AbgByYWYAAOA12EzdAARBREVUYWRwc78O0g7ZDuEOBQPqDvMOBw9yInJvdwDCoZEhyA4AAMwOYQByAACgEilvJHduQXJyb3cAAKDFIW8kd25BcnJvdwAAoJUhcSV1aWxpYnJpdW0AAKBuKWUAZQBBoKUiciJyb3cAAKClIW8AdwBuAGEAcgByAG8A9wAQA2UAcgAAAUxS+Q4AD2UkZnRBcnJvdwAAoJYh6SRnaHRBcnJvdwCglyFpAGyg0gNvAG4ApWPpIW5nbmFjAHIAAOA12LDcaSJsZGUAaGFtAGwAO4DcANxAgAREYmNkZWZvc3YALQ8xDzUPNw89D3IPdg97D4AP4SFzaACgqyJhAHIAAKDrKnkAEmThIXNobKCpIgCg5ioAAWVyQQ9DDwCgwSKAAWJ0eQBJD00Paw9hAHIAAKAWIGmgFiDjIWFsAAJCTFNUWA9cD18PZg9hAHIAAKAjIukhbmV8YGUkcGFyYXRvcgAAoFgnaSJsZGUAAKBAItQkaGluU3BhY2UAoAogcgAA4DXYGd1wAGYAAOA12E3dYwByAADgNdix3GQiYXNoAACgqiKAAmNlZm9zAI4PkQ+VD5kPng/pIXJjdGHkIWdlAKDAInIAAOA12BrdcABmAADgNdhO3WMAcgAA4DXYstwAAmZpb3OqD64Prw+0D3IAAOA12BvdnmNwAGYAAOA12E/dYwByAADgNdiz3IAEQUlVYWNmb3N1AMgPyw/OD9EP2A/gD+QP6Q/uD2MAeQAvZGMAeQAHZGMAeQAuZGMAdQB0AGUAO4DdAN1AAAFpedwP3w9yAGMAdmErZHIAAOA12BzdcABmAADgNdhQ3WMAcgAA4DXYtNxtAGwAeGEABEhhY2RlZm9z/g8BEAUQDRAQEB0QIBAkEGMAeQAWZGMidXRlAHlhAAFheQkQDBDyIW9ufWEXZG8AdAB7YfIBFRAAABwQbwBXAGkAZAB0AOgAVAhhAJZjcgAAoCghcABmAACgJCFjAHIAAOA12LXc4QtCEEkQTRAAAGcQbRByEAAAAAAAAAAAeRCKEJcQ8hD9EAAAGxEhETIROREAAD4RYwB1AHQAZQA7gOEA4UByImV2ZQADYYCiPiJFZGl1eQBWEFkQWxBgEGUQAOA+IjMDAKA/InIAYwA7gOIA4kB0AGUAO4C0ALRAMGRsAGkAZwA7gOYA5kByoGEgAOA12B7dcgBhAHYAZQA7gOAA4EAAAWVwfBCGEAABZnCAEIQQ8yF5bQCgNSHoAIMQaABhALFjAAFhcI0QWwAAAWNskRCTEHIAAWFnAACgPypkApwQAAAAALEQAKInImFkc3ajEKcQqRCuEG4AZAAAoFUqAKBcKmwib3BlAACgWCoAoFoqAKMgImVsbXJzersQvRDAEN0Q5RDtEACgpCllAACgICJzAGQAYaAhImEEzhDQENIQ1BDWENgQ2hDcEACgqCkAoKkpAKCqKQCgqykAoKwpAKCtKQCgrikAoK8pdAB2oB8iYgBkoL4iAKCdKQABcHTpEOwQaAAAoCIixWDhIXJyAKB8IwABZ3D1EPgQbwBuAAVhZgAA4DXYUt0Ao0giRWFlaW9wBxEJEQ0RDxESERQRAKBwKuMhaXIAoG8qAKBKImQAAKBLInMAJ2DyIW94ZaBIIvEADhFpAG4AZwA7gOUA5UCAAWN0eQAmESoRKxFyAADgNdi23CpgbQBwAGWgSCLxAPgBaQBsAGQAZQA7gOMA40BtAGwAO4DkAORAAAFjaUERRxFvAG4AaQBuAPQA6AFuAHQAAKARKgAITmFiY2RlZmlrbG5vcHJzdWQRaBGXEZ8RpxGrEdIR1hErEjASexKKEn0RThNbE3oTbwB0AACg7SoAAWNybBGJEWsAAAJjZXBzdBF4EX0RghHvIW5nAKBMInAjc2lsb24A9mNyImltZQAAoDUgaQBtAGWgPSJxAACgzSJ2AY0RkRFlAGUAAKC9ImUAZABnoAUjZQAAoAUjcgBrAHSgtSPiIXJrAKC2IwABb3mjEaYRbgDnAHcRMWTxIXVvAKAeIIACY21wcnQAtBG5Eb4RwRHFEeEhdXPloDUi5ABwInR5dgAAoLApcwDpAH0RbgBvAPUA6gCAAWFodwDLEcwRzhGyYwCgNiHlIWVuAKBsInIAAOA12B/dZwCAA2Nvc3R1dncA4xHyEQUSEhIhEiYSKRKAAWFpdQDpEesR7xHwAKMFcgBjAACg7yVwAACgwyKAAWRwdAD4EfwRABJvAHQAAKAAKuwhdXMAoAEqaSJtZXMAAKACKnECCxIAAAAADxLjIXVwAKAGKmEAcgAAoAUm8iNpYW5nbGUAAWR1GhIeEu8hd24AoL0lcAAAoLMlcCJsdXMAAKAEKmUA5QBCD+UAkg9hInJvdwAAoA0pgAFha28ANhJoEncSAAFjbjoSZRJrAIABbHN0AEESRxJNEm8jemVuZ2UAAKDrKXEAdQBhAHIA5QBcBPIjaWFuZ2xlgKG0JWRscgBYElwSYBLvIXduAKC+JeUhZnQAoMIlaSJnaHQAAKC4JWsAAKAjJLEBbRIAAHUSsgFxEgAAcxIAoJIlAKCRJTQAAKCTJWMAawAAoIglAAFlb38ShxJx4D0A5SD1IWl2AOBhIuUgdAAAoBAjAAJwdHd4kRKVEpsSnxJmAADgNdhT3XSgpSJvAG0AAKClIvQhaWUAoMgiAAZESFVWYmRobXB0dXayEsES0RLgEvcS+xIKExoTHxMjEygTNxMAAkxSbHK5ErsSvRK/EgCgVyUAoFQlAKBWJQCgUyUAolAlRFVkdckSyxLNEs8SAKBmJQCgaSUAoGQlAKBnJQACTFJsctgS2hLcEt4SAKBdJQCgWiUAoFwlAKBZJQCjUSVITFJobHLrEu0S7xLxEvMS9RIAoGwlAKBjJQCgYCUAoGslAKBiJQCgXyVvAHgAAKDJKQACTFJscgITBBMGEwgTAKBVJQCgUiUAoBAlAKAMJQCiACVEVWR1EhMUExYTGBMAoGUlAKBoJQCgLCUAoDQlaSJudXMAAKCfIuwhdXMAoJ4iaSJtZXMAAKCgIgACTFJsci8TMRMzEzUTAKBbJQCgWCUAoBglAKAUJQCjAiVITFJobHJCE0QTRhNIE0oTTBMAoGolAKBhJQCgXiUAoDwlAKAkJQCgHCUAAWV2UhNVE3YA5QD5AGIAYQByADuApgCmQAACY2Vpb2ITZhNqE24TcgAA4DXYt9xtAGkAAKBPIG0A5aA9IogRbAAAoVwAYmh0E3YTAKDFKfMhdWIAoMgnbAF+E4QTbABloCIgdAAAoCIgcAAAoU4iRWWJE4sTAKCuKvGgTyI8BeEMqRMAAN8TABQDFB8UAAAjFDQUAAAAAIUUAAAAAI0UAAAAANcU4xT3FPsUAACIFQAAlhWAAWNwcgCuE7ET1RP1IXRlB2GAoikiYWJjZHMAuxO/E8QTzhPSE24AZAAAoEQqciJjdXAAAKBJKgABYXXIE8sTcAAAoEsqcAAAoEcqbwB0AACgQCoA4CkiAP4AAWVv2RPcE3QAAKBBIO4ABAUAAmFlaXXlE+8T9RP4E/AB6hMAAO0TcwAAoE0qbwBuAA1hZABpAGwAO4DnAOdAcgBjAAlhcABzAHOgTCptAACgUCpvAHQAC2GAAWRtbgAIFA0UEhRpAGwAO4C4ALhAcCJ0eXYAAKCyKXQAAIGiADtlGBQZFKJAcgBkAG8A9ABiAXIAAOA12CDdgAFjZWkAKBQqFDIUeQBHZGMAawBtoBMn4SFyawCgEyfHY3IAAKPLJUVjZWZtcz8UQRRHFHcUfBSAFACgwykAocYCZWxGFEkUcQAAoFciZQBhAlAUAAAAAGAUciJyb3cAAAFsclYUWhTlIWZ0AKC6IWkiZ2h0AACguyGAAlJTYWNkAGgUaRRrFG8UcxSuYACgyCRzAHQAAKCbIukhcmMAoJoi4SFzaACgnSJuImludAAAoBAqaQBkAACg7yrjIWlyAKDCKfUhYnN1oGMmaQB0AACgYybsApMUmhS2FAAAwxRvAG4AZaA6APGgVCKrAG0CnxQAAAAAoxRhAHSgLABAYAChASJmbKcUqRTuABMNZQAAAW14rhSyFOUhbnQAoAEiZQDzANIB5wG6FAAAwBRkoEUibwB0AACgbSpuAPQAzAGAAWZyeQDIFMsUzhQA4DXYVN1vAOQA1wEAgakAO3MeAdMUcgAAoBchAAFhb9oU3hRyAHIAAKC1IXMAcwAAoBcnAAFjdeYU6hRyAADgNdi43AABYnDuFPIUZaDPKgCg0SploNAqAKDSKuQhb3QAoO8igANkZWxwcnZ3AAYVEBUbFSEVRBVlFYQV4SFycgABbHIMFQ4VAKA4KQCgNSlwAhYVAAAAABkVcgAAoN4iYwAAoN8i4SFycnCgtiEAoD0pgKIqImJjZG9zACsVMBU6FT4VQRVyImNhcAAAoEgqAAFhdTQVNxVwAACgRipwAACgSipvAHQAAKCNInIAAKBFKgDgKiIA/gACYWxydksVURVuFXMVcgByAG2gtyEAoDwpeQCAAWV2dwBYFWUVaRVxAHACXxUAAAAAYxVyAGUA4wAXFXUA4wAZFWUAZQAAoM4iZSJkZ2UAAKDPImUAbgA7gKQApEBlI2Fycm93AAABbHJ7FX8V5SFmdACgtiFpImdodAAAoLchZQDkAG0VAAFjaYsVkRVvAG4AaQBuAPQAkwFuAHQAAKAxImwiY3R5AACgLSOACUFIYWJjZGVmaGlqbG9yc3R1d3oAuBW7Fb8V1RXgFegV+RUKFhUWHxZUFlcWZRbFFtsW7xb7FgUXChdyAPIAtAJhAHIAAKBlKQACZ2xyc8YVyhXOFdAV5yFlcgCgICDlIXRoAKA4IfIA9QxoAHagECAAoKMiawHZFd4VYSJyb3cAAKAPKWEA4wBfAgABYXnkFecV8iFvbg9hNGQAoUYhYW/tFfQVAAFnciEC8RVyAACgyiF0InNlcQAAoHcqgAFnbG0A/xUCFgUWO4CwALBAdABhALRjcCJ0eXYAAKCxKQABaXIOFhIW8yFodACgfykA4DXYId1hAHIAAAFschsWHRYAoMMhAKDCIYACYWVnc3YAKBauAjYWOhY+Fm0AAKHEIm9zLhY0Fm4AZABzoMQi9SFpdACgZiZhIm1tYQDdY2kAbgAAoPIiAKH3AGlvQxZRFmQAZQAAgfcAO29KFksW90BuI3RpbWVzAACgxyJuAPgAUBZjAHkAUmRjAG8CXhYAAAAAYhZyAG4AAKAeI28AcAAAoA0jgAJscHR1dwBuFnEWdRaSFp4W7CFhciRgZgAA4DXYVd0AotkCZW1wc30WhBaJFo0WcQBkoFAibwB0AACgUSJpIm51cwAAoDgi7CF1cwCgFCLxInVhcmUAoKEiYgBsAGUAYgBhAHIAdwBlAGQAZwDlANcAbgCAAWFkaAClFqoWtBZyAHIAbwD3APUMbwB3AG4AYQByAHIAbwB3APMA8xVhI3Jwb29uAAABbHK8FsAWZQBmAPQAHBZpAGcAaAD0AB4WYgHJFs8WawBhAHIAbwD3AJILbwLUFgAAAADYFnIAbgAAoB8jbwBwAACgDCOAAWNvdADhFukW7BYAAXJ55RboFgDgNdi53FVkbAAAoPYp8iFvaxFhAAFkcvMW9xZvAHQAAKDxImkA5qC/JVsSAAFhaP8WAhdyAPIANQNhAPIA1wvhIm5nbGUAoKYpAAFjaQ4XEBd5AF9k5yJyYXJyAKD/JwAJRGFjZGVmZ2xtbm9wcXJzdHV4MRc4F0YXWxcyBF4XaRd5F40XrBe0F78X2RcVGCEYLRg1GEAYAAFEbzUXgRZvAPQA+BUAAWNzPBdCF3UAdABlADuA6QDpQPQhZXIAoG4qAAJhaW95TRdQF1YXWhfyIW9uG2FyAGOgViI7gOoA6kDsIW9uAKBVIk1kbwB0ABdhAAFEcmIXZhdvAHQAAKBSIgDgNdgi3XKhmipuF3QXYQB2AGUAO4DoAOhAZKCWKm8AdAAAoJgqgKGZKmlscwCAF4UXhxfuInRlcnMAoOcjAKATIWSglSpvAHQAAKCXKoABYXBzAJMXlheiF2MAcgATYXQAeQBzogUinxcAAAAAoRdlAHQAAKAFInAAMaADIDMBqRerFwCgBCAAoAUgAAFnc7AXsRdLYXAAAKACIAABZ3C4F7sXbwBuABlhZgAA4DXYVt2AAWFscwDFF8sXzxdyAHOg1SJsAACg4yl1AHMAAKBxKmkAAKG1A2x21RfYF28AbgC1Y/VjAAJjc3V24BfoF/0XEBgAAWlv5BdWF3IAYwAAoFYiaQLuFwAAAADwF+0ADQThIW50AAFnbPUX+Rd0AHIAAKCWKuUhc3MAoJUqgAFhZWkAAxgGGAoYbABzAD1gcwB0AACgXyJ2AESgYSJEAACgeCrwImFyc2wAoOUpAAFEYRkYHRhvAHQAAKBTInIAcgAAoHEpgAFjZGkAJxgqGO0XcgAAoC8hbwD0AIwCAAFhaDEYMhi3YzuA8ADwQAABbXI5GD0YbAA7gOsA60BvAACgrCCAAWNpcABGGEgYSxhsACFgcwD0ACwEAAFlb08YVxhjAHQAYQB0AGkAbwDuABoEbgBlAG4AdABpAGEAbADlADME4Ql1GAAAgRgAAIMYiBgAAAAAoRilGAAAqhgAALsYvhjRGAAA1xgnGWwAbABpAG4AZwBkAG8AdABzAGUA8QBlF3kARGRtImFsZQAAoEAmgAFpbHIAjRiRGJ0Y7CFpZwCgA/tpApcYAAAAAJoYZwAAoAD7aQBnAACgBPsA4DXYI93sIWlnAKAB++whaWcA4GYAagCAAWFsdACvGLIYthh0AACgbSZpAGcAAKAC+24AcwAAoLElbwBmAJJh8AHCGAAAxhhmAADgNdhX3QABYWvJGMwYbADsAGsEdqDUIgCg2SphI3J0aW50AACgDSoAAWFv2hgiGQABY3PeGB8ZsQPnGP0YBRkSGRUZAAAdGbID7xjyGPQY9xj5GAAA+xg7gL0AvUAAoFMhO4C8ALxAAKBVIQCgWSEAoFshswEBGQAAAxkAoFQhAKBWIbQCCxkOGQAAAAAQGTuAvgC+QACgVyEAoFwhNQAAoFghtgEZGQAAGxkAoFohAKBdITgAAKBeIWwAAKBEIHcAbgAAoCIjYwByAADgNdi73IAIRWFiY2RlZmdpamxub3JzdHYARhlKGVoZXhlmGWkZkhmWGZkZnRmgGa0ZxhnLGc8Z4BkjGmygZyIAoIwqgAFjbXAAUBlTGVgZ9SF0ZfVhbQBhAOSgswM6FgCghipyImV2ZQAfYQABaXliGWUZcgBjAB1hM2RvAHQAIWGAoWUibHFzAMYEcBl6GfGhZSLOBAAAdhlsAGEAbgD0AN8EgKF+KmNkbACBGYQZjBljAACgqSpvAHQAb6CAKmyggioAoIQqZeDbIgD+cwAAoJQqcgAA4DXYJN3noGsirATtIWVsAKA3IWMAeQBTZIChdyJFYWoApxmpGasZAKCSKgCgpSoAoKQqAAJFYWVztBm2Gb0ZwhkAoGkicABwoIoq8iFveACgiipxoIgq8aCIKrUZaQBtAACg5yJwAGYAAOA12FjdYQB2AOUAYwIAAWNp0xnWGXIAAKAKIW0AAKFzImVs3BneGQCgjioAoJAqAIM+ADtjZGxxco0E6xn0GfgZ/BkBGgABY2nvGfEZAKCnKnIAAKB6Km8AdAAAoNci0CFhcgCglSl1ImVzdAAAoHwqgAJhZGVscwAKGvQZFhrVBCAa8AEPGgAAFBpwAHIAbwD4AFkZcgAAoHgpcQAAAWxxxAQbGmwAZQBzAPMASRlpAO0A5AQAAWVuJxouGnIjdG5lcXEAAOBpIgD+xQAsGgAFQWFiY2Vma29zeUAaQxpmGmoabRqDGocalhrCGtMacgDyAMwCAAJpbG1yShpOGlAaVBpyAHMA8ABxD2YAvWBpAGwA9AASBQABZHJYGlsaYwB5AEpkAKGUIWN3YBpkGmkAcgAAoEgpAKCtIWEAcgAAoA8h6SFyYyVhgAFhbHIAcxp7Gn8a8iF0c3WgZSZpAHQAAKBlJuwhaXAAoCYg4yFvbgCguSJyAADgNdgl3XMAAAFld4wakRphInJvdwAAoCUpYSJyb3cAAKAmKYACYW1vcHIAnxqjGqcauhq+GnIAcgAAoP8h9CFodACgOyJrAAABbHKsGrMaZSRmdGFycm93AACgqSHpJGdodGFycm93AKCqIWYAAOA12Fnd4iFhcgCgFSCAAWNsdADIGswa0BpyAADgNdi93GEAcwDoAGka8iFvaydhAAFicNca2xr1IWxsAKBDIOghZW4AoBAg4Qr2GgAA/RoAAAgbExsaGwAAIRs7GwAAAAA+G2IbmRuVG6sbAACyG80b0htjAHUAdABlADuA7QDtQAChYyBpeQEbBhtyAGMAO4DuAO5AOGQAAWN4CxsNG3kANWRjAGwAO4ChAKFAAAFmcssCFhsA4DXYJt1yAGEAdgBlADuA7ADsQIChSCFpbm8AJxsyGzYbAAFpbisbLxtuAHQAAKAMKnQAAKAtIuYhaW4AoNwpdABhAACgKSHsIWlnM2GAAWFvcABDG1sbXhuAAWNndABJG0sbWRtyACthgAFlbHAAcQVRG1UbaQBuAOUAyAVhAHIA9AByBWgAMWFmAACgtyJlAGQAtWEAoggiY2ZvdGkbbRt1G3kb4SFyZQCgBSFpAG4AdKAeImkAZQAAoN0pZABvAPQAWxsAoisiY2VscIEbhRuPG5QbYQBsAACguiIAAWdyiRuNG2UAcgDzACMQ4wCCG2EicmhrAACgFyryIW9kAKA8KgACY2dwdJ8boRukG6gbeQBRZG8AbgAvYWYAAOA12FrdYQC5Y3UAZQBzAHQAO4C/AL9AAAFjabUbuRtyAADgNdi+3G4AAKIIIkVkc3bCG8QbyBvQAwCg+SJvAHQAAKD1Inag9CIAoPMiaaBiIOwhZGUpYesB1hsAANkbYwB5AFZkbAA7gO8A70AAA2NmbW9zdeYb7hvyG/Ub+hsFHAABaXnqG+0bcgBjADVhOWRyAADgNdgn3eEhdGg3YnAAZgAA4DXYW93jAf8bAAADHHIAAOA12L/c8iFjeVhk6yFjeVRkAARhY2ZnaGpvcxUcGhwiHCYcKhwtHDAcNRzwIXBhdqC6A/BjAAFleR4cIRzkIWlsN2E6ZHIAAOA12CjdciJlZW4AOGFjAHkARWRjAHkAXGRwAGYAAOA12FzdYwByAADgNdjA3IALQUJFSGFiY2RlZmdoamxtbm9wcnN0dXYAXhxtHHEcdRx5HN8cBx0dHTwd3B3tHfEdAR4EHh0eLB5FHrwewx7hHgkfPR9LH4ABYXJ0AGQcZxxpHHIA8gBvB/IAxQLhIWlsAKAbKeEhcnIAoA4pZ6BmIgCgiyphAHIAAKBiKWMJjRwAAJAcAACVHAAAAAAAAAAAAACZHJwcAACmHKgcrRwAANIc9SF0ZTph7SJwdHl2AKC0KXIAYQDuAFoG4iFkYbtjZwAAoegnZGyhHKMcAKCRKeUAiwYAoIUqdQBvADuAqwCrQHIAgKOQIWJmaGxwc3QAuhy/HMIcxBzHHMoczhxmoOQhcwAAoB8pcwAAoB0p6wCyGnAAAKCrIWwAAKA5KWkAbQAAoHMpbAAAoKIhAKGrKmFl1hzaHGkAbAAAoBkpc6CtKgDgrSoA/oABYWJyAOUc6RztHHIAcgAAoAwpcgBrAACgcicAAWFr8Rz4HGMAAAFla/Yc9xx7YFtgAAFlc/wc/hwAoIspbAAAAWR1Ax0FHQCgjykAoI0pAAJhZXV5Dh0RHRodHB3yIW9uPmEAAWRpFR0YHWkAbAA8YewAowbiAPccO2QAAmNxcnMkHScdLB05HWEAAKA2KXUAbwDyoBwgqhEAAWR1MB00HeghYXIAoGcpcyJoYXIAAKBLKWgAAKCyIQCiZCJmZ3FzRB1FB5Qdnh10AIACYWhscnQATh1WHWUdbB2NHXIicm93AHSgkCFhAOkAzxxhI3Jwb29uAAABZHVeHWId7yF3bgCgvSFwAACgvCHlJGZ0YXJyb3dzAKDHIWkiZ2h0AIABYWhzAHUdex2DHXIicm93APOglCGdBmEAcgBwAG8AbwBuAPMAzgtxAHUAaQBnAGEAcgByAG8A9wBlGugkcmVldGltZXMAoMsi8aFkIk0HAACaHWwAYQBuAPQAXgcAon0qY2Rnc6YdqR2xHbcdYwAAoKgqbwB0AG+gfypyoIEqAKCDKmXg2iIA/nMAAKCTKoACYWRlZ3MAwB3GHcod1h3ZHXAAcAByAG8A+ACmHG8AdAAAoNYicQAAAWdxzx3SHXQA8gBGB2cAdADyAHQcdADyAFMHaQDtAGMHgAFpbHIA4h3mHeod8yFodACgfClvAG8A8gDKBgDgNdgp3UWgdiIAoJEqYQH1Hf4dcgAAAWR1YB35HWygvCEAoGopbABrAACghCVjAHkAWWQAomoiYWNodAweDx4VHhkecgDyAGsdbwByAG4AZQDyAGAW4SFyZACgaylyAGkAAKD6JQABaW8hHiQe5CFvdEBh9SFzdGGgsCPjIWhlAKCwIwACRWFlczMeNR48HkEeAKBoInAAcKCJKvIhb3gAoIkqcaCHKvGghyo0HmkAbQAAoOYiAARhYm5vcHR3elIeXB5fHoUelh6mHqsetB4AAW5yVh5ZHmcAAKDsJ3IAAKD9IXIA6wCwBmcAgAFsbXIAZh52Hnse5SFmdAABYXKIB2weaQBnAGgAdABhAHIAcgBvAPcAkwfhInBzdG8AoPwnaQBnAGgAdABhAHIAcgBvAPcAmgdwI2Fycm93AAABbHKNHpEeZQBmAPQAxhxpImdodAAAoKwhgAFhZmwAnB6fHqIecgAAoIUpAOA12F3ddQBzAACgLSppIm1lcwAAoDQqYQGvHrMecwB0AACgFyLhAIoOZaHKJbkeRhLuIWdlAKDKJWEAcgBsoCgAdAAAoJMpgAJhY2htdADMHs8e1R7bHt0ecgDyAJ0GbwByAG4AZQDyANYWYQByAGSgyyEAoG0pAKAOIHIAaQAAoL8iAANhY2hpcXTrHu8e1QfzHv0eBh/xIXVvAKA5IHIAAOA12MHcbQDloXIi+h4AAPweAKCNKgCgjyoAAWJ19xwBH28AcqAYIACgGiDyIW9rQmEAhDwAO2NkaGlscXJCBhcfxh0gHyQfKB8sHzEfAAFjaRsfHR8AoKYqcgAAoHkqcgBlAOUAkx3tIWVzAKDJIuEhcnIAoHYpdSJlc3QAAKB7KgABUGk1HzkfYQByAACglillocMlAgdfEnIAAAFkdUIfRx9zImhhcgAAoEop6CFhcgCgZikAAWVuTx9WH3IjdG5lcXEAAOBoIgD+xQBUHwAHRGFjZGVmaGlsbm9wc3VuH3Ifoh+rH68ftx+7H74f5h/uH/MfBwj/HwsgxCFvdACgOiIAAmNscHJ5H30fiR+eH3IAO4CvAK9AAAFldIEfgx8AoEImZaAgJ3MAZQAAoCAnc6CmIXQAbwCAoaYhZGx1AJQfmB+cH28AdwDuAHkDZQBmAPQA6gbwAOkO6yFlcgCgriUAAW95ph+qH+0hbWEAoCkqPGThIXNoAKAUIOElc3VyZWRhbmdsZQCgISJyAADgNdgq3W8AAKAnIYABY2RuAMQfyR/bH3IAbwA7gLUAtUBhoiMi0B8AANMf1x9zAPQAKxFpAHIAAKDwKm8AdAA7gLcAt0B1AHMA4qESIh4TAADjH3WgOCIAoCoqYwHqH+0fcAAAoNsq8gB+GnAAbAB1APMACAgAAWRw9x/7H+UhbHMAoKciZgAA4DXYXt0AAWN0AyAHIHIAAOA12MLc8CFvcwCgPiJsobwDECAVIPQiaW1hcACguCJhAPAAEyAADEdMUlZhYmNkZWZnaGlqbG1vcHJzdHV2dzwgRyBmIG0geSCqILgg2iDeIBEhFSEyIUMhTSFQIZwhnyHSIQAiIyKLIrEivyIUIwABZ3RAIEMgAODZIjgD9uBrItIgBwmAAWVsdABNIF8gYiBmAHQAAAFhclMgWCByInJvdwAAoM0h6SRnaHRhcnJvdwCgziEA4NgiOAP24Goi0iBfCekkZ2h0YXJyb3cAoM8hAAFEZHEgdSDhIXNoAKCvIuEhc2gAoK4igAJiY25wdACCIIYgiSCNIKIgbABhAACgByL1IXRlRGFnAADgICLSIACiSSJFaW9wlSCYIJwgniAA4HAqOANkAADgSyI4A3MASWFyAG8A+AAyCnUAcgBhoG4mbADzoG4mmwjzAa8gAACzIHAAO4CgAKBAbQBwAOXgTiI4AyoJgAJhZW91eQDBIMogzSDWINkg8AHGIAAAyCAAoEMqbwBuAEhh5CFpbEZhbgBnAGSgRyJvAHQAAOBtKjgDcAAAoEIqPWThIXNoAKATIACjYCJBYWRxc3jpIO0g+SD+IAIhDCFyAHIAAKDXIXIAAAFocvIg9SBrAACgJClvoJch9wAGD28AdAAA4FAiOAN1AGkA9gC7CAABZWkGIQohYQByAACgKCntAN8I6SFzdPOgBCLlCHIAAOA12CvdAAJFZXN0/wgcISshLiHxoXEiIiEAABMJ8aFxIgAJAAAnIWwAYQBuAPQAEwlpAO0AGQlyoG8iAKBvIoABQWFwADghOyE/IXIA8gBeIHIAcgAAoK4hYQByAACg8ipzogsiSiEAAAAAxwtkoPwiAKD6ImMAeQBaZIADQUVhZGVzdABcIV8hYiFmIWkhkyGWIXIA8gBXIADgZiI4A3IAcgAAoJohcgAAoCUggKFwImZxcwBwIYQhjiF0AAABYXJ1IXohcgByAG8A9wBlIWkAZwBoAHQAYQByAHIAbwD3AD4h8aFwImAhAACKIWwAYQBuAPQAZwlz4H0qOAMAoG4iaQDtAG0JcqBuImkA5aDqIkUJaQDkADoKAAFwdKMhpyFmAADgNdhf3YCBrAA7aW4AriGvIcchrEBuAIChCSJFZHYAtyG6Ib8hAOD5IjgDbwB0AADg9SI4A+EB1gjEIcYhAKD3IgCg9iJpAHagDCLhAagJzyHRIQCg/iIAoP0igAFhb3IA2CHsIfEhcgCAoSYiYXN0AOAh5SHpIWwAbABlAOwAywhsAADg/SrlIADgAiI4A2wiaW50AACgFCrjoYAi9yEAAPohdQDlAJsJY+CvKjgDZaCAIvEAkwkAAkFhaXQHIgoiFyIeInIA8gBsIHIAcgAAoZshY3cRIhQiAOAzKTgDAOCdITgDZyRodGFycm93AACgmyFyAGkA5aDrIr4JgANjaGltcHF1AC8iPCJHIpwhTSJQIloigKGBImNlcgA2Iv0JOSJ1AOUABgoA4DXYw9zvIXJ0bQKdIQAAAABEImEAcgDhAOEhbQBloEEi8aBEIiYKYQDyAMsIcwB1AAABYnBWIlgi5QDUCeUA3wmAAWJjcABgInMieCKAoYQiRWVzAGci7glqIgDgxSo4A2UAdABl4IIi0iBxAPGgiCJoImMAZaCBIvEA/gmAoYUiRWVzAH8iFgqCIgDgxio4A2UAdABl4IMi0iBxAPGgiSKAIgACZ2lscpIilCKaIpwi7AAMCWwAZABlADuA8QDxQOcAWwlpI2FuZ2xlAAABbHKkIqoi5SFmdGWg6iLxAEUJaSJnaHQAZaDrIvEAvgltoL0DAKEjAGVzuCK8InIAbwAAoBYhcAAAoAcggARESGFkZ2lscnMAziLSItYi2iLeIugi7SICIw8j4SFzaACgrSLhIXJyAKAEKXAAAOBNItIg4SFzaACgrCIAAWV04iLlIgDgZSLSIADgPgDSIG4iZmluAACg3imAAUFldADzIvci+iJyAHIAAKACKQDgZCLSIHLgPADSIGkAZQAA4LQi0iAAAUF0BiMKI3IAcgAAoAMp8iFpZQDgtSLSIGkAbQAA4Dwi0iCAAUFhbgAaIx4jKiNyAHIAAKDWIXIAAAFociMjJiNrAACgIylvoJYh9wD/DuUhYXIAoCcpUxJqFAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAVCMAAF4jaSN/I4IjjSOeI8AUAAAAAKYjwCMAANoj3yMAAO8jHiQvJD8kRCQAAWNzVyNsFHUAdABlADuA8wDzQAABaXlhI2cjcgBjoJoiO4D0APRAPmSAAmFiaW9zAHEjdCN3I3EBeiNzAOgAdhTsIWFjUWF2AACgOCrvIWxkAKC8KewhaWdTYQABY3KFI4kjaQByAACgvykA4DXYLN1vA5QjAAAAAJYjAACcI24A22JhAHYAZQA7gPIA8kAAoMEpAAFibaEjjAphAHIAAKC1KQACYWNpdKwjryO6I70jcgDyAFkUAAFpcrMjtiNyAACgvinvIXNzAKC7KW4A5QDZCgCgwCmAAWFlaQDFI8gjyyNjAHIATWFnAGEAyWOAAWNkbgDRI9Qj1iPyIW9uv2MAoLYpdQDzAHgBcABmAADgNdhg3YABYWVsAOQj5yPrI3IAAKC3KXIAcAAAoLkpdQDzAHwBAKMoImFkaW9zdvkj/CMPJBMkFiQbJHIA8gBeFIChXSplZm0AAyQJJAwkcgBvoDQhZgAAoDQhO4CqAKpAO4C6ALpA5yFvZgCgtiJyAACgVipsIm9wZQAAoFcqAKBbKoABY2xvACMkJSQrJPIACCRhAHMAaAA7gPgA+EBsAACgmCJpAGwBMyQ4JGQAZQA7gPUA9UBlAHMAYaCXInMAAKA2Km0AbAA7gPYA9kDiIWFyAKA9I+EKXiQAAHokAAB8JJQkAACYJKkkAAAAALUkEQsAAPAkAAAAAAQleiUAAIMlcgCAoSUiYXN0AGUkbyQBCwCBtgA7bGokayS2QGwAZQDsABgDaQJ1JAAAAAB4JG0AAKDzKgCg/Sp5AD9kcgCAAmNpbXB0AIUkiCSLJJkSjyRuAHQAJWBvAGQALmBpAGwAAKAwIOUhbmsAoDEgcgAA4DXYLd2AAWltbwCdJKAkpCR2oMYD1WNtAGEA9AD+B24AZQAAoA4m9KHAA64kAAC0JGMjaGZvcmsAAKDUItZjAAFhdbgkxCRuAAABY2u9JMIkawBooA8hAKAOIfYAaRpzAACkKwBhYmNkZW1zdNMkIRPXJNsk4STjJOck6yTjIWlyAKAjKmkAcgAAoCIqAAFvdYsW3yQAoCUqAKByKm4AO4CxALFAaQBtAACgJip3AG8AAKAnKoABaXB1APUk+iT+JO4idGludACgFSpmAADgNdhh3W4AZAA7gKMAo0CApHoiRWFjZWlub3N1ABMlFSUYJRslTCVRJVklSSV1JQCgsypwAACgtyp1AOUAPwtjoK8qgKJ6ImFjZW5zACclLSU0JTYlSSVwAHAAcgBvAPgAFyV1AHIAbAB5AGUA8QA/C/EAOAuAAWFlcwA8JUElRSXwInByb3gAoLkqcQBxAACgtSppAG0AAKDoImkA7QBEC20AZQDzoDIgIguAAUVhcwBDJVclRSXwAEAlgAFkZnAATwtfJXElgAFhbHMAZSVpJW0l7CFhcgCgLiPpIW5lAKASI/UhcmYAoBMjdKAdIu8AWQvyIWVsAKCwIgABY2l9JYElcgAA4DXYxdzIY24iY3NwAACgCCAAA2Zpb3BzdZElKxuVJZolnyWkJXIAAOA12C7dcABmAADgNdhi3XIiaW1lAACgVyBjAHIAAOA12MbcgAFhZW8AqiW6JcAldAAAAWVpryW2JXIAbgBpAG8AbgDzABkFbgB0AACgFipzAHQAZaA/APEACRj0AG0LgApBQkhhYmNkZWZoaWxtbm9wcnN0dXgA4yXyJfYl+iVpJpAmpia9JtUm5ib4JlonaCdxJ3UnnietJ7EnyCfiJ+cngAFhcnQA6SXsJe4lcgDyAJkM8gD6AuEhaWwAoBwpYQByAPIA3BVhAHIAAKBkKYADY2RlbnFydAAGJhAmEyYYJiYmKyZaJgABZXUKJg0mAOA9IjEDdABlAFVhaQDjACAN7SJwdHl2AKCzKWcAgKHpJ2RlbAAgJiImJCYAoJIpAKClKeUA9wt1AG8AO4C7ALtAcgAApZIhYWJjZmhscHN0dz0mQCZFJkcmSiZMJk4mUSZVJlgmcAAAoHUpZqDlIXMAAKAgKQCgMylzAACgHinrALka8ACVHmwAAKBFKWkAbQAAoHQpbAAAoKMhAKCdIQABYWleJmImaQBsAACgGilvAG6gNiJhAGwA8wB2C4ABYWJyAG8mciZ2JnIA8gAvEnIAawAAoHMnAAFha3omgSZjAAABZWt/JoAmfWBdYAABZXOFJocmAKCMKWwAAAFkdYwmjiYAoI4pAKCQKQACYWV1eZcmmiajJqUm8iFvbllhAAFkaZ4moSZpAGwAV2HsAA8M4gCAJkBkAAJjbHFzrSawJrUmuiZhAACgNylkImhhcgAAoGkpdQBvAPKgHSCjAWgAAKCzIYABYWNnAMMm0iaUC2wAgKEcIWlwcwDLJs4migxuAOUAoAxhAHIA9ADaC3QAAKCtJYABaWxyANsm3ybjJvMhaHQAoH0pbwBvAPIANgwA4DXYL90AAWFv6ib1JnIAAAFkde8m8SYAoMEhbKDAIQCgbCl2oMED8WOAAWducwD+Jk4nUCdoAHQAAANhaGxyc3QKJxInISc1Jz0nRydyInJvdwB0oJIhYQDpAFYmYSNycG9vbgAAAWR1GiceJ28AdwDuAPAmcAAAoMAh5SFmdAABYWgnJy0ncgByAG8AdwDzAAkMYQByAHAAbwBvAG4A8wATBGklZ2h0YXJyb3dzAACgySFxAHUAaQBnAGEAcgByAG8A9wBZJugkcmVldGltZXMAoMwiZwDaYmkAbgBnAGQAbwB0AHMAZQDxABwYgAFhaG0AYCdjJ2YncgDyAAkMYQDyABMEAKAPIG8idXN0AGGgsSPjIWhlAKCxI+0haWQAoO4qAAJhYnB0fCeGJ4knmScAAW5ygCeDJ2cAAKDtJ3IAAKD+IXIA6wAcDIABYWZsAI8nkieVJ3IAAKCGKQDgNdhj3XUAcwAAoC4qaSJtZXMAAKA1KgABYXCiJ6gncgBnoCkAdAAAoJQp7yJsaW50AKASKmEAcgDyADwnAAJhY2hxuCe8J6EMwCfxIXVvAKA6IHIAAOA12MfcAAFidYAmxCdvAPKgGSCoAYABaGlyAM4n0ifWJ3IAZQDlAE0n7SFlcwCgyiJpAIChuSVlZmwAXAxjEt4n9CFyaQCgzinsInVoYXIAoGgpAKAeIWENBSgJKA0oSyhVKIYoAACLKLAoAAAAAOMo5ygAABApJCkxKW0pcSmHKaYpAACYKgAAAACxKmMidXRlAFthcQB1AO8ABR+ApHsiRWFjZWlucHN5ABwoHignKCooLygyKEEoRihJKACgtCrwASMoAAAlKACguCpvAG4AYWF1AOUAgw1koLAqaQBsAF9hcgBjAF1hgAFFYXMAOCg6KD0oAKC2KnAAAKC6KmkAbQAAoOki7yJsaW50AKATKmkA7QCIDUFkbwB0AGKixSKRFgAAAABTKACgZiqAA0FhY21zdHgAYChkKG8ocyh1KHkogihyAHIAAKDYIXIAAAFocmkoayjrAJAab6CYIfcAzAd0ADuApwCnQGkAO2D3IWFyAKApKW0AAAFpbn4ozQBuAHUA8wDOAHQAAKA2J3IA7+A12DDdIxkAAmFjb3mRKJUonSisKHIAcAAAoG8mAAFoeZkonChjAHkASWRIZHIAdABtAqUoAAAAAKgoaQDkAFsPYQByAGEA7ABsJDuArQCtQAABZ22zKLsobQBhAAChwwNmdroouijCY4CjPCJkZWdsbnByAMgozCjPKNMo1yjaKN4obwB0AACgairxoEMiCw5FoJ4qAKCgKkWgnSoAoJ8qZQAAoEYi7CF1cwCgJCrhIXJyAKByKWEAcgDyAPwMAAJhZWl07Sj8KAEpCCkAAWxz8Sj4KGwAcwBlAHQAbQDpAH8oaABwAACgMyrwImFyc2wAoOQpAAFkbFoPBSllAACgIyNloKoqc6CsKgDgrCoA/oABZmxwABUpGCkfKfQhY3lMZGKgLwBhoMQpcgAAoD8jZgAA4DXYZN1hAAABZHIoKRcDZQBzAHWgYCZpAHQAAKBgJoABY3N1ADYpRilhKQABYXU6KUApcABzoJMiAOCTIgD+cABzoJQiAOCUIgD+dQAAAWJwSylWKQChjyJlcz4NUCllAHQAZaCPIvEAPw0AoZAiZXNIDVspZQB0AGWgkCLxAEkNAKGhJWFmZilbBHIAZQFrKVwEAKChJWEAcgDyAAMNAAJjZW10dyl7KX8pgilyAADgNdjI3HQAbQDuAM4AaQDsAAYpYQByAOYAVw0AAWFyiimOKXIA5qAGJhESAAFhbpIpoylpImdodAAAAWVwmSmgKXAAcwBpAGwAbwDuANkXaADpAKAkcwCvYIACYmNtbnAArin8KY4NJSooKgCkgiJFZGVtbnByc7wpvinCKcgpzCnUKdgp3CkAoMUqbwB0AACgvSpkoIYibwB0AACgwyr1IWx0AKDBKgABRWXQKdIpAKDLKgCgiiLsIXVzAKC/KuEhcnIAoHkpgAFlaXUA4inxKfQpdAAAoYIiZW7oKewpcQDxoIYivSllAHEA8aCKItEpbQAAoMcqAAFicPgp+ikAoNUqAKDTKmMAgKJ7ImFjZW5zAAcqDSoUKhYqRihwAHAAcgBvAPgAIyh1AHIAbAB5AGUA8QCDDfEAfA2AAWFlcwAcKiIqPShwAHAAcgBvAPgAPChxAPEAOShnAACgaiYApoMiMTIzRWRlaGxtbnBzPCo/KkIqRSpHKlIqWCpjKmcqaypzKncqO4C5ALlAO4CyALJAO4CzALNAAKDGKgABb3NLKk4qdAAAoL4qdQBiAACg2CpkoIcibwB0AACgxCpzAAABb3VdKmAqbAAAoMknYgAAoNcq4SFycgCgeyn1IWx0AKDCKgABRWVvKnEqAKDMKgCgiyLsIXVzAKDAKoABZWl1AH0qjCqPKnQAAKGDImVugyqHKnEA8aCHIkYqZQBxAPGgiyJwKm0AAKDIKgABYnCTKpUqAKDUKgCg1iqAAUFhbgCdKqEqrCpyAHIAAKDZIXIAAAFocqYqqCrrAJUab6CZIfcAxQf3IWFyAKAqKWwAaQBnADuA3wDfQOELzyrZKtwq6SrsKvEqAAD1KjQrAAAAAAAAAAAAAEwrbCsAAHErvSsAAAAAAADRK3IC1CoAAAAA2CrnIWV0AKAWI8RjcgDrAOUKgAFhZXkA4SrkKucq8iFvbmVh5CFpbGNhQmRvAPQAIg5sInJlYwAAoBUjcgAA4DXYMd0AAmVpa2/7KhIrKCsuK/IBACsAAAkrZQAAATRm6g0EK28AcgDlAOsNYQBzorgDECsAAAAAEit5AG0A0WMAAWNuFislK2sAAAFhcxsrIStwAHAAcgBvAPgAFw5pAG0AAKA8InMA8AD9DQABYXMsKyEr8AAXDnIAbgA7gP4A/kDsATgrOyswG2QA5QBnAmUAcwCAgdcAO2JkAEMrRCtJK9dAYaCgInIAAKAxKgCgMCqAAWVwcwBRK1MraSvhAAkh4qKkIlsrXysAAAAAYytvAHQAAKA2I2kAcgAAoPEqb+A12GXdcgBrAACg2irhAHgociJpbWUAAKA0IIABYWlwAHYreSu3K2QA5QC+DYADYWRlbXBzdACFK6MrmiunK6wrsCuzK24iZ2xlAACitSVkbHFykCuUK5ornCvvIXduAKC/JeUhZnRloMMl8QACBwCgXCJpImdodABloLkl8QBdDG8AdAAAoOwlaSJudXMAAKA6KuwhdXMAoDkqYgAAoM0p6SFtZQCgOyrlInppdW0AoOIjgAFjaHQAwivKK80rAAFyecYrySsA4DXYydxGZGMAeQBbZPIhb2tnYQABaW/UK9creAD0ANERaCJlYWQAAAFsct4r5ytlAGYAdABhAHIAcgBvAPcAXQbpJGdodGFycm93AKCgIQAJQUhhYmNkZmdobG1vcHJzdHV3CiwNLBEsHSwnLDEsQCxLLFIsYix6LIQsjyzLLOgs7Sz/LAotcgDyAAkDYQByAACgYykAAWNyFSwbLHUAdABlADuA+gD6QPIACQ1yAOMBIywAACUseQBeZHYAZQBtYQABaXkrLDAscgBjADuA+wD7QENkgAFhYmgANyw6LD0scgDyANEO7CFhY3FhYQDyAOAOAAFpckQsSCzzIWh0AKB+KQDgNdgy3XIAYQB2AGUAO4D5APlAYQFWLF8scgAAAWxyWixcLACgvyEAoL4hbABrAACggCUAAWN0Zix2LG8CbCwAAAAAcyxyAG4AZaAcI3IAAKAcI28AcAAAoA8jcgBpAACg+CUAAWFsfiyBLGMAcgBrYTuAqACoQAABZ3CILIssbwBuAHNhZgAA4DXYZt0AA2FkaGxzdZksniynLLgsuyzFLHIAcgBvAPcACQ1vAHcAbgBhAHIAcgBvAPcA2A5hI3Jwb29uAAABbHKvLLMsZQBmAPQAWyxpAGcAaAD0AF0sdQDzAKYOaQAAocUDaGzBLMIs0mNvAG4AxWPwI2Fycm93cwCgyCGAAWNpdADRLOEs5CxvAtcsAAAAAN4scgBuAGWgHSNyAACgHSNvAHAAAKAOI24AZwBvYXIAaQAAoPklYwByAADgNdjK3IABZGlyAPMs9yz6LG8AdAAAoPAi7CFkZWlhaQBmoLUlAKC0JQABYW0DLQYtcgDyAMosbAA7gPwA/EDhIm5nbGUAoKcpgAdBQkRhY2RlZmxub3Byc3oAJy0qLTAtNC2bLZ0toS2/LcMtxy3TLdgt3C3gLfwtcgDyABADYQByAHag6CoAoOkqYQBzAOgA/gIAAW5yOC08LechcnQAoJwpgANla25wcnN0AJkpSC1NLVQtXi1iLYItYQBwAHAA4QAaHG8AdABoAGkAbgDnAKEXgAFoaXIAoSmzJFotbwBwAPQAdCVooJUh7wD4JgABaXVmLWotZwBtAOEAuygAAWJwbi14LXMjZXRuZXEAceCKIgD+AODLKgD+cyNldG5lcQBx4IsiAP4A4MwqAP4AAWhyhi2KLWUAdADhABIraSNhbmdsZQAAAWxyki2WLeUhZnQAoLIiaSJnaHQAAKCzInkAMmThIXNoAKCiIoABZWxyAKcttC24LWKiKCKuLQAAAACyLWEAcgAAoLsicQAAoFoi7CFpcACg7iIAAWJ0vC1eD2EA8gBfD3IAAOA12DPddAByAOkAlS1zAHUAAAFicM0t0C0A4IIi0iAA4IMi0iBwAGYAAOA12GfdcgBvAPAAWQt0AHIA6QCaLQABY3XkLegtcgAA4DXYy9wAAWJw7C30LW4AAAFFZXUt8S0A4IoiAP5uAAABRWV/LfktAOCLIgD+6SJnemFnAKCaKYADY2Vmb3BycwANLhAuJS4pLiMuLi40LukhcmN1YQABZGkULiEuAAFiZxguHC5hAHIAAKBfKmUAcaAnIgCgWSLlIXJwAKAYIXIAAOA12DTdcABmAADgNdho3WWgQCJhAHQA6ABqD2MAcgAA4DXYzNzjCuQRUC4AAFQuAABYLmIuAAAAAGMubS5wLnQuAAAAAIguki4AAJouJxIqEnQAcgDpAB0ScgAA4DXYNd0AAUFhWy5eLnIA8gDnAnIA8gCTB75jAAFBYWYuaS5yAPIA4AJyAPIAjAdhAPAAeh5pAHMAAKD7IoABZHB0APgReS6DLgABZmx9LoAuAOA12GnddQDzAP8RaQBtAOUABBIAAUFhiy6OLnIA8gDuAnIA8gCaBwABY3GVLgoScgAA4DXYzdwAAXB0nS6hLmwAdQDzACUScgDpACASAARhY2VmaW9zdbEuvC7ELsguzC7PLtQu2S5jAAABdXm2LrsudABlADuA/QD9QE9kAAFpecAuwy5yAGMAd2FLZG4AO4ClAKVAcgAA4DXYNt1jAHkAV2RwAGYAAOA12GrdYwByAADgNdjO3AABY23dLt8ueQBOZGwAO4D/AP9AAAVhY2RlZmhpb3N38y73Lv8uAi8MLxAvEy8YLx0vIi9jInV0ZQB6YQABYXn7Lv4u8iFvbn5hN2RvAHQAfGEAAWV0Bi8KL3QAcgDmAB8QYQC2Y3IAAOA12DfdYwB5ADZk5yJyYXJyAKDdIXAAZgAA4DXYa91jAHIAAOA12M/cAAFqbiYvKC8AoA0gagAAoAwg");
  }
});

// ../../node_modules/entities/dist/internal/bin-trie-flags.js
var BinTrieFlags;
var init_bin_trie_flags = __esm({
  "../../node_modules/entities/dist/internal/bin-trie-flags.js"() {
    (function(BinTrieFlags2) {
      BinTrieFlags2[BinTrieFlags2["VALUE_LENGTH"] = 49152] = "VALUE_LENGTH";
      BinTrieFlags2[BinTrieFlags2["FLAG13"] = 8192] = "FLAG13";
      BinTrieFlags2[BinTrieFlags2["BRANCH_LENGTH"] = 8064] = "BRANCH_LENGTH";
      BinTrieFlags2[BinTrieFlags2["JUMP_TABLE"] = 127] = "JUMP_TABLE";
    })(BinTrieFlags || (BinTrieFlags = {}));
  }
});

// ../../node_modules/entities/dist/decode.js
function isNumber(code) {
  return code >= CharCodes.ZERO && code <= CharCodes.NINE;
}
function isHexadecimalCharacter(code) {
  return code >= CharCodes.UPPER_A && code <= CharCodes.UPPER_F || code >= CharCodes.LOWER_A && code <= CharCodes.LOWER_F;
}
function isAsciiAlphaNumeric(code) {
  return code >= CharCodes.UPPER_A && code <= CharCodes.UPPER_Z || code >= CharCodes.LOWER_A && code <= CharCodes.LOWER_Z || isNumber(code);
}
function isEntityInAttributeInvalidEnd(code) {
  return code === CharCodes.EQUALS || isAsciiAlphaNumeric(code);
}
function determineBranch(decodeTree, current, nodeIndex, char) {
  const branchCount = (current & BinTrieFlags.BRANCH_LENGTH) >> 7;
  const jumpOffset = current & BinTrieFlags.JUMP_TABLE;
  if (branchCount === 0) {
    return jumpOffset !== 0 && char === jumpOffset ? nodeIndex : -1;
  }
  if (jumpOffset) {
    const value = char - jumpOffset;
    return value < 0 || value >= branchCount ? -1 : decodeTree[nodeIndex + value] - 1;
  }
  const packedKeySlots = branchCount + 1 >> 1;
  let lo = 0;
  let hi = branchCount - 1;
  while (lo <= hi) {
    const mid = lo + hi >>> 1;
    const slot = mid >> 1;
    const packed = decodeTree[nodeIndex + slot];
    const midKey = packed >> (mid & 1) * 8 & 255;
    if (midKey < char) {
      lo = mid + 1;
    } else if (midKey > char) {
      hi = mid - 1;
    } else {
      return decodeTree[nodeIndex + packedKeySlots + mid];
    }
  }
  return -1;
}
var CharCodes, TO_LOWER_BIT, EntityDecoderState, DecodingMode, EntityDecoder;
var init_decode = __esm({
  "../../node_modules/entities/dist/decode.js"() {
    init_decode_codepoint();
    init_bin_trie_flags();
    init_decode_data_html();
    (function(CharCodes2) {
      CharCodes2[CharCodes2["NUM"] = 35] = "NUM";
      CharCodes2[CharCodes2["SEMI"] = 59] = "SEMI";
      CharCodes2[CharCodes2["EQUALS"] = 61] = "EQUALS";
      CharCodes2[CharCodes2["ZERO"] = 48] = "ZERO";
      CharCodes2[CharCodes2["NINE"] = 57] = "NINE";
      CharCodes2[CharCodes2["LOWER_A"] = 97] = "LOWER_A";
      CharCodes2[CharCodes2["LOWER_F"] = 102] = "LOWER_F";
      CharCodes2[CharCodes2["LOWER_X"] = 120] = "LOWER_X";
      CharCodes2[CharCodes2["LOWER_Z"] = 122] = "LOWER_Z";
      CharCodes2[CharCodes2["UPPER_A"] = 65] = "UPPER_A";
      CharCodes2[CharCodes2["UPPER_F"] = 70] = "UPPER_F";
      CharCodes2[CharCodes2["UPPER_Z"] = 90] = "UPPER_Z";
    })(CharCodes || (CharCodes = {}));
    TO_LOWER_BIT = 32;
    (function(EntityDecoderState2) {
      EntityDecoderState2[EntityDecoderState2["EntityStart"] = 0] = "EntityStart";
      EntityDecoderState2[EntityDecoderState2["NumericStart"] = 1] = "NumericStart";
      EntityDecoderState2[EntityDecoderState2["NumericDecimal"] = 2] = "NumericDecimal";
      EntityDecoderState2[EntityDecoderState2["NumericHex"] = 3] = "NumericHex";
      EntityDecoderState2[EntityDecoderState2["NamedEntity"] = 4] = "NamedEntity";
    })(EntityDecoderState || (EntityDecoderState = {}));
    (function(DecodingMode2) {
      DecodingMode2[DecodingMode2["Legacy"] = 0] = "Legacy";
      DecodingMode2[DecodingMode2["Strict"] = 1] = "Strict";
      DecodingMode2[DecodingMode2["Attribute"] = 2] = "Attribute";
    })(DecodingMode || (DecodingMode = {}));
    EntityDecoder = class {
      decodeTree;
      emitCodePoint;
      errors;
      constructor(decodeTree, emitCodePoint, errors) {
        this.decodeTree = decodeTree;
        this.emitCodePoint = emitCodePoint;
        this.errors = errors;
      }
      /** The current state of the decoder. */
      state = EntityDecoderState.EntityStart;
      /** Characters that were consumed while parsing an entity. */
      consumed = 1;
      /**
       * The result of the entity.
       *
       * Either the result index of a numeric entity, or the codepoint of a
       * numeric entity.
       */
      result = 0;
      /** The current index in the decode tree. */
      treeIndex = 0;
      /** The number of characters that were consumed in excess. */
      excess = 1;
      /** The mode in which the decoder is operating. */
      decodeMode = DecodingMode.Strict;
      /** The number of characters that have been consumed in the current run. */
      runConsumed = 0;
      /**
       * Resets the instance to make it reusable.
       * @param decodeMode Entity decoding mode to use.
       */
      startEntity(decodeMode) {
        this.decodeMode = decodeMode;
        this.state = EntityDecoderState.EntityStart;
        this.result = 0;
        this.treeIndex = 0;
        this.excess = 1;
        this.consumed = 1;
        this.runConsumed = 0;
      }
      /**
       * Write an entity to the decoder. This can be called multiple times with partial entities.
       * If the entity is incomplete, the decoder will return -1.
       *
       * Mirrors the implementation of `getDecoder`, but with the ability to stop decoding if the
       * entity is incomplete, and resume when the next string is written.
       * @param input The string containing the entity (or a continuation of the entity).
       * @param offset The offset at which the entity begins. Should be 0 if this is not the first call.
       * @returns The number of characters that were consumed, or -1 if the entity is incomplete.
       */
      write(input, offset) {
        switch (this.state) {
          case EntityDecoderState.EntityStart: {
            if (input.charCodeAt(offset) === CharCodes.NUM) {
              this.state = EntityDecoderState.NumericStart;
              this.consumed += 1;
              return this.stateNumericStart(input, offset + 1);
            }
            this.state = EntityDecoderState.NamedEntity;
            return this.stateNamedEntity(input, offset);
          }
          case EntityDecoderState.NumericStart: {
            return this.stateNumericStart(input, offset);
          }
          case EntityDecoderState.NumericDecimal: {
            return this.stateNumericDecimal(input, offset);
          }
          case EntityDecoderState.NumericHex: {
            return this.stateNumericHex(input, offset);
          }
          case EntityDecoderState.NamedEntity: {
            return this.stateNamedEntity(input, offset);
          }
        }
      }
      /**
       * Switches between the numeric decimal and hexadecimal states.
       *
       * Equivalent to the `Numeric character reference state` in the HTML spec.
       * @param input The string containing the entity (or a continuation of the entity).
       * @param offset The current offset.
       * @returns The number of characters that were consumed, or -1 if the entity is incomplete.
       */
      stateNumericStart(input, offset) {
        if (offset >= input.length) {
          return -1;
        }
        if ((input.charCodeAt(offset) | TO_LOWER_BIT) === CharCodes.LOWER_X) {
          this.state = EntityDecoderState.NumericHex;
          this.consumed += 1;
          return this.stateNumericHex(input, offset + 1);
        }
        this.state = EntityDecoderState.NumericDecimal;
        return this.stateNumericDecimal(input, offset);
      }
      /**
       * Parses a hexadecimal numeric entity.
       *
       * Equivalent to the `Hexademical character reference state` in the HTML spec.
       * @param input The string containing the entity (or a continuation of the entity).
       * @param offset The current offset.
       * @returns The number of characters that were consumed, or -1 if the entity is incomplete.
       */
      stateNumericHex(input, offset) {
        while (offset < input.length) {
          const char = input.charCodeAt(offset);
          if (isNumber(char) || isHexadecimalCharacter(char)) {
            const digit = char <= CharCodes.NINE ? char - CharCodes.ZERO : (char | TO_LOWER_BIT) - CharCodes.LOWER_A + 10;
            this.result = this.result * 16 + digit;
            this.consumed++;
            offset++;
          } else {
            return this.emitNumericEntity(char, 3);
          }
        }
        return -1;
      }
      /**
       * Parses a decimal numeric entity.
       *
       * Equivalent to the `Decimal character reference state` in the HTML spec.
       * @param input The string containing the entity (or a continuation of the entity).
       * @param offset The current offset.
       * @returns The number of characters that were consumed, or -1 if the entity is incomplete.
       */
      stateNumericDecimal(input, offset) {
        while (offset < input.length) {
          const char = input.charCodeAt(offset);
          if (isNumber(char)) {
            this.result = this.result * 10 + (char - CharCodes.ZERO);
            this.consumed++;
            offset++;
          } else {
            return this.emitNumericEntity(char, 2);
          }
        }
        return -1;
      }
      /**
       * Validate and emit a numeric entity.
       *
       * Implements the logic from the `Hexademical character reference start
       * state` and `Numeric character reference end state` in the HTML spec.
       * @param lastCp The last code point of the entity. Used to see if the
       *               entity was terminated with a semicolon.
       * @param expectedLength The minimum number of characters that should be
       *                       consumed. Used to validate that at least one digit
       *                       was consumed.
       * @returns The number of characters that were consumed.
       */
      emitNumericEntity(lastCp, expectedLength) {
        if (this.consumed <= expectedLength) {
          this.errors?.absenceOfDigitsInNumericCharacterReference(this.consumed);
          return 0;
        }
        if (lastCp === CharCodes.SEMI) {
          this.consumed += 1;
        } else if (this.decodeMode === DecodingMode.Strict) {
          return 0;
        }
        this.emitCodePoint(replaceCodePoint(this.result), this.consumed);
        if (this.errors) {
          if (lastCp !== CharCodes.SEMI) {
            this.errors.missingSemicolonAfterCharacterReference();
          }
          this.errors.validateNumericCharacterReference(this.result);
        }
        return this.consumed;
      }
      /**
       * Parses a named entity.
       *
       * Equivalent to the `Named character reference state` in the HTML spec.
       * @param input The string containing the entity (or a continuation of the entity).
       * @param offset The current offset.
       * @returns The number of characters that were consumed, or -1 if the entity is incomplete.
       */
      stateNamedEntity(input, offset) {
        const { decodeTree } = this;
        let current = decodeTree[this.treeIndex];
        let valueLength = (current & BinTrieFlags.VALUE_LENGTH) >> 14;
        while (offset < input.length) {
          if (valueLength === 0 && (current & BinTrieFlags.FLAG13) !== 0) {
            const runLength = (current & BinTrieFlags.BRANCH_LENGTH) >> 7;
            if (this.runConsumed === 0) {
              const firstChar = current & BinTrieFlags.JUMP_TABLE;
              if (input.charCodeAt(offset) !== firstChar) {
                return this.result === 0 ? 0 : this.emitNotTerminatedNamedEntity();
              }
              offset++;
              this.excess++;
              this.runConsumed++;
            }
            while (this.runConsumed < runLength) {
              if (offset >= input.length) {
                return -1;
              }
              const charIndexInPacked = this.runConsumed - 1;
              const packedWord = decodeTree[this.treeIndex + 1 + (charIndexInPacked >> 1)];
              const expectedChar = charIndexInPacked % 2 === 0 ? packedWord & 255 : packedWord >> 8 & 255;
              if (input.charCodeAt(offset) !== expectedChar) {
                this.runConsumed = 0;
                return this.result === 0 ? 0 : this.emitNotTerminatedNamedEntity();
              }
              offset++;
              this.excess++;
              this.runConsumed++;
            }
            this.runConsumed = 0;
            this.treeIndex += 1 + (runLength >> 1);
            current = decodeTree[this.treeIndex];
            valueLength = (current & BinTrieFlags.VALUE_LENGTH) >> 14;
          }
          if (offset >= input.length)
            break;
          const char = input.charCodeAt(offset);
          if (char === CharCodes.SEMI && valueLength !== 0 && (current & BinTrieFlags.FLAG13) !== 0) {
            return this.emitNamedEntityData(this.treeIndex, valueLength, this.consumed + this.excess);
          }
          this.treeIndex = determineBranch(decodeTree, current, this.treeIndex + Math.max(1, valueLength), char);
          if (this.treeIndex < 0) {
            return this.result === 0 || // If we are parsing an attribute
            this.decodeMode === DecodingMode.Attribute && // We shouldn't have consumed any characters after the entity,
            (valueLength === 0 || // And there should be no invalid characters.
            isEntityInAttributeInvalidEnd(char)) ? 0 : this.emitNotTerminatedNamedEntity();
          }
          current = decodeTree[this.treeIndex];
          valueLength = (current & BinTrieFlags.VALUE_LENGTH) >> 14;
          if (valueLength !== 0) {
            if (char === CharCodes.SEMI) {
              return this.emitNamedEntityData(this.treeIndex, valueLength, this.consumed + this.excess);
            }
            if (this.decodeMode !== DecodingMode.Strict && (current & BinTrieFlags.FLAG13) === 0) {
              this.result = this.treeIndex;
              this.consumed += this.excess;
              this.excess = 0;
            }
          }
          offset++;
          this.excess++;
        }
        return -1;
      }
      /**
       * Emit a named entity that was not terminated with a semicolon.
       * @returns The number of characters consumed.
       */
      emitNotTerminatedNamedEntity() {
        const { result: result2, decodeTree } = this;
        const valueLength = (decodeTree[result2] & BinTrieFlags.VALUE_LENGTH) >> 14;
        this.emitNamedEntityData(result2, valueLength, this.consumed);
        this.errors?.missingSemicolonAfterCharacterReference();
        return this.consumed;
      }
      /**
       * Emit a named entity.
       * @param result The index of the entity in the decode tree.
       * @param valueLength The number of bytes in the entity.
       * @param consumed The number of characters consumed.
       * @returns The number of characters consumed.
       */
      emitNamedEntityData(result2, valueLength, consumed) {
        const { decodeTree } = this;
        this.emitCodePoint(valueLength === 1 ? decodeTree[result2] & ~(BinTrieFlags.VALUE_LENGTH | BinTrieFlags.FLAG13) : decodeTree[result2 + 1], consumed);
        if (valueLength === 3) {
          this.emitCodePoint(decodeTree[result2 + 2], consumed);
        }
        return consumed;
      }
      /**
       * Signal to the parser that the end of the input was reached.
       *
       * Remaining data will be emitted and relevant errors will be produced.
       * @returns The number of characters consumed.
       */
      end() {
        switch (this.state) {
          case EntityDecoderState.NamedEntity: {
            return this.result !== 0 && (this.decodeMode !== DecodingMode.Attribute || this.result === this.treeIndex) ? this.emitNotTerminatedNamedEntity() : 0;
          }
          // Otherwise, emit a numeric entity if we have one.
          case EntityDecoderState.NumericDecimal: {
            return this.emitNumericEntity(0, 2);
          }
          case EntityDecoderState.NumericHex: {
            return this.emitNumericEntity(0, 3);
          }
          case EntityDecoderState.NumericStart: {
            this.errors?.absenceOfDigitsInNumericCharacterReference(this.consumed);
            return 0;
          }
          case EntityDecoderState.EntityStart: {
            return 0;
          }
        }
      }
    };
  }
});

// ../../node_modules/parse5/dist/common/html.js
function getTagID(tagName) {
  var _a;
  return (_a = TAG_NAME_TO_ID.get(tagName)) !== null && _a !== void 0 ? _a : TAG_ID.UNKNOWN;
}
var NS, ATTRS, DOCUMENT_MODE, TAG_NAMES, TAG_ID, TAG_NAME_TO_ID, $, SPECIAL_ELEMENTS, NUMBERED_HEADERS, UNESCAPED_TEXT;
var init_html = __esm({
  "../../node_modules/parse5/dist/common/html.js"() {
    (function(NS2) {
      NS2["HTML"] = "http://www.w3.org/1999/xhtml";
      NS2["MATHML"] = "http://www.w3.org/1998/Math/MathML";
      NS2["SVG"] = "http://www.w3.org/2000/svg";
      NS2["XLINK"] = "http://www.w3.org/1999/xlink";
      NS2["XML"] = "http://www.w3.org/XML/1998/namespace";
      NS2["XMLNS"] = "http://www.w3.org/2000/xmlns/";
    })(NS || (NS = {}));
    (function(ATTRS2) {
      ATTRS2["TYPE"] = "type";
      ATTRS2["ACTION"] = "action";
      ATTRS2["ENCODING"] = "encoding";
      ATTRS2["PROMPT"] = "prompt";
      ATTRS2["NAME"] = "name";
      ATTRS2["COLOR"] = "color";
      ATTRS2["FACE"] = "face";
      ATTRS2["SIZE"] = "size";
    })(ATTRS || (ATTRS = {}));
    (function(DOCUMENT_MODE2) {
      DOCUMENT_MODE2["NO_QUIRKS"] = "no-quirks";
      DOCUMENT_MODE2["QUIRKS"] = "quirks";
      DOCUMENT_MODE2["LIMITED_QUIRKS"] = "limited-quirks";
    })(DOCUMENT_MODE || (DOCUMENT_MODE = {}));
    (function(TAG_NAMES2) {
      TAG_NAMES2["A"] = "a";
      TAG_NAMES2["ADDRESS"] = "address";
      TAG_NAMES2["ANNOTATION_XML"] = "annotation-xml";
      TAG_NAMES2["APPLET"] = "applet";
      TAG_NAMES2["AREA"] = "area";
      TAG_NAMES2["ARTICLE"] = "article";
      TAG_NAMES2["ASIDE"] = "aside";
      TAG_NAMES2["B"] = "b";
      TAG_NAMES2["BASE"] = "base";
      TAG_NAMES2["BASEFONT"] = "basefont";
      TAG_NAMES2["BGSOUND"] = "bgsound";
      TAG_NAMES2["BIG"] = "big";
      TAG_NAMES2["BLOCKQUOTE"] = "blockquote";
      TAG_NAMES2["BODY"] = "body";
      TAG_NAMES2["BR"] = "br";
      TAG_NAMES2["BUTTON"] = "button";
      TAG_NAMES2["CAPTION"] = "caption";
      TAG_NAMES2["CENTER"] = "center";
      TAG_NAMES2["CODE"] = "code";
      TAG_NAMES2["COL"] = "col";
      TAG_NAMES2["COLGROUP"] = "colgroup";
      TAG_NAMES2["DD"] = "dd";
      TAG_NAMES2["DESC"] = "desc";
      TAG_NAMES2["DETAILS"] = "details";
      TAG_NAMES2["DIALOG"] = "dialog";
      TAG_NAMES2["DIR"] = "dir";
      TAG_NAMES2["DIV"] = "div";
      TAG_NAMES2["DL"] = "dl";
      TAG_NAMES2["DT"] = "dt";
      TAG_NAMES2["EM"] = "em";
      TAG_NAMES2["EMBED"] = "embed";
      TAG_NAMES2["FIELDSET"] = "fieldset";
      TAG_NAMES2["FIGCAPTION"] = "figcaption";
      TAG_NAMES2["FIGURE"] = "figure";
      TAG_NAMES2["FONT"] = "font";
      TAG_NAMES2["FOOTER"] = "footer";
      TAG_NAMES2["FOREIGN_OBJECT"] = "foreignObject";
      TAG_NAMES2["FORM"] = "form";
      TAG_NAMES2["FRAME"] = "frame";
      TAG_NAMES2["FRAMESET"] = "frameset";
      TAG_NAMES2["H1"] = "h1";
      TAG_NAMES2["H2"] = "h2";
      TAG_NAMES2["H3"] = "h3";
      TAG_NAMES2["H4"] = "h4";
      TAG_NAMES2["H5"] = "h5";
      TAG_NAMES2["H6"] = "h6";
      TAG_NAMES2["HEAD"] = "head";
      TAG_NAMES2["HEADER"] = "header";
      TAG_NAMES2["HGROUP"] = "hgroup";
      TAG_NAMES2["HR"] = "hr";
      TAG_NAMES2["HTML"] = "html";
      TAG_NAMES2["I"] = "i";
      TAG_NAMES2["IMG"] = "img";
      TAG_NAMES2["IMAGE"] = "image";
      TAG_NAMES2["INPUT"] = "input";
      TAG_NAMES2["IFRAME"] = "iframe";
      TAG_NAMES2["KEYGEN"] = "keygen";
      TAG_NAMES2["LABEL"] = "label";
      TAG_NAMES2["LI"] = "li";
      TAG_NAMES2["LINK"] = "link";
      TAG_NAMES2["LISTING"] = "listing";
      TAG_NAMES2["MAIN"] = "main";
      TAG_NAMES2["MALIGNMARK"] = "malignmark";
      TAG_NAMES2["MARQUEE"] = "marquee";
      TAG_NAMES2["MATH"] = "math";
      TAG_NAMES2["MENU"] = "menu";
      TAG_NAMES2["META"] = "meta";
      TAG_NAMES2["MGLYPH"] = "mglyph";
      TAG_NAMES2["MI"] = "mi";
      TAG_NAMES2["MO"] = "mo";
      TAG_NAMES2["MN"] = "mn";
      TAG_NAMES2["MS"] = "ms";
      TAG_NAMES2["MTEXT"] = "mtext";
      TAG_NAMES2["NAV"] = "nav";
      TAG_NAMES2["NOBR"] = "nobr";
      TAG_NAMES2["NOFRAMES"] = "noframes";
      TAG_NAMES2["NOEMBED"] = "noembed";
      TAG_NAMES2["NOSCRIPT"] = "noscript";
      TAG_NAMES2["OBJECT"] = "object";
      TAG_NAMES2["OL"] = "ol";
      TAG_NAMES2["OPTGROUP"] = "optgroup";
      TAG_NAMES2["OPTION"] = "option";
      TAG_NAMES2["P"] = "p";
      TAG_NAMES2["PARAM"] = "param";
      TAG_NAMES2["PLAINTEXT"] = "plaintext";
      TAG_NAMES2["PRE"] = "pre";
      TAG_NAMES2["RB"] = "rb";
      TAG_NAMES2["RP"] = "rp";
      TAG_NAMES2["RT"] = "rt";
      TAG_NAMES2["RTC"] = "rtc";
      TAG_NAMES2["RUBY"] = "ruby";
      TAG_NAMES2["S"] = "s";
      TAG_NAMES2["SCRIPT"] = "script";
      TAG_NAMES2["SEARCH"] = "search";
      TAG_NAMES2["SECTION"] = "section";
      TAG_NAMES2["SELECT"] = "select";
      TAG_NAMES2["SOURCE"] = "source";
      TAG_NAMES2["SMALL"] = "small";
      TAG_NAMES2["SPAN"] = "span";
      TAG_NAMES2["STRIKE"] = "strike";
      TAG_NAMES2["STRONG"] = "strong";
      TAG_NAMES2["STYLE"] = "style";
      TAG_NAMES2["SUB"] = "sub";
      TAG_NAMES2["SUMMARY"] = "summary";
      TAG_NAMES2["SUP"] = "sup";
      TAG_NAMES2["TABLE"] = "table";
      TAG_NAMES2["TBODY"] = "tbody";
      TAG_NAMES2["TEMPLATE"] = "template";
      TAG_NAMES2["TEXTAREA"] = "textarea";
      TAG_NAMES2["TFOOT"] = "tfoot";
      TAG_NAMES2["TD"] = "td";
      TAG_NAMES2["TH"] = "th";
      TAG_NAMES2["THEAD"] = "thead";
      TAG_NAMES2["TITLE"] = "title";
      TAG_NAMES2["TR"] = "tr";
      TAG_NAMES2["TRACK"] = "track";
      TAG_NAMES2["TT"] = "tt";
      TAG_NAMES2["U"] = "u";
      TAG_NAMES2["UL"] = "ul";
      TAG_NAMES2["SVG"] = "svg";
      TAG_NAMES2["VAR"] = "var";
      TAG_NAMES2["WBR"] = "wbr";
      TAG_NAMES2["XMP"] = "xmp";
    })(TAG_NAMES || (TAG_NAMES = {}));
    (function(TAG_ID2) {
      TAG_ID2[TAG_ID2["UNKNOWN"] = 0] = "UNKNOWN";
      TAG_ID2[TAG_ID2["A"] = 1] = "A";
      TAG_ID2[TAG_ID2["ADDRESS"] = 2] = "ADDRESS";
      TAG_ID2[TAG_ID2["ANNOTATION_XML"] = 3] = "ANNOTATION_XML";
      TAG_ID2[TAG_ID2["APPLET"] = 4] = "APPLET";
      TAG_ID2[TAG_ID2["AREA"] = 5] = "AREA";
      TAG_ID2[TAG_ID2["ARTICLE"] = 6] = "ARTICLE";
      TAG_ID2[TAG_ID2["ASIDE"] = 7] = "ASIDE";
      TAG_ID2[TAG_ID2["B"] = 8] = "B";
      TAG_ID2[TAG_ID2["BASE"] = 9] = "BASE";
      TAG_ID2[TAG_ID2["BASEFONT"] = 10] = "BASEFONT";
      TAG_ID2[TAG_ID2["BGSOUND"] = 11] = "BGSOUND";
      TAG_ID2[TAG_ID2["BIG"] = 12] = "BIG";
      TAG_ID2[TAG_ID2["BLOCKQUOTE"] = 13] = "BLOCKQUOTE";
      TAG_ID2[TAG_ID2["BODY"] = 14] = "BODY";
      TAG_ID2[TAG_ID2["BR"] = 15] = "BR";
      TAG_ID2[TAG_ID2["BUTTON"] = 16] = "BUTTON";
      TAG_ID2[TAG_ID2["CAPTION"] = 17] = "CAPTION";
      TAG_ID2[TAG_ID2["CENTER"] = 18] = "CENTER";
      TAG_ID2[TAG_ID2["CODE"] = 19] = "CODE";
      TAG_ID2[TAG_ID2["COL"] = 20] = "COL";
      TAG_ID2[TAG_ID2["COLGROUP"] = 21] = "COLGROUP";
      TAG_ID2[TAG_ID2["DD"] = 22] = "DD";
      TAG_ID2[TAG_ID2["DESC"] = 23] = "DESC";
      TAG_ID2[TAG_ID2["DETAILS"] = 24] = "DETAILS";
      TAG_ID2[TAG_ID2["DIALOG"] = 25] = "DIALOG";
      TAG_ID2[TAG_ID2["DIR"] = 26] = "DIR";
      TAG_ID2[TAG_ID2["DIV"] = 27] = "DIV";
      TAG_ID2[TAG_ID2["DL"] = 28] = "DL";
      TAG_ID2[TAG_ID2["DT"] = 29] = "DT";
      TAG_ID2[TAG_ID2["EM"] = 30] = "EM";
      TAG_ID2[TAG_ID2["EMBED"] = 31] = "EMBED";
      TAG_ID2[TAG_ID2["FIELDSET"] = 32] = "FIELDSET";
      TAG_ID2[TAG_ID2["FIGCAPTION"] = 33] = "FIGCAPTION";
      TAG_ID2[TAG_ID2["FIGURE"] = 34] = "FIGURE";
      TAG_ID2[TAG_ID2["FONT"] = 35] = "FONT";
      TAG_ID2[TAG_ID2["FOOTER"] = 36] = "FOOTER";
      TAG_ID2[TAG_ID2["FOREIGN_OBJECT"] = 37] = "FOREIGN_OBJECT";
      TAG_ID2[TAG_ID2["FORM"] = 38] = "FORM";
      TAG_ID2[TAG_ID2["FRAME"] = 39] = "FRAME";
      TAG_ID2[TAG_ID2["FRAMESET"] = 40] = "FRAMESET";
      TAG_ID2[TAG_ID2["H1"] = 41] = "H1";
      TAG_ID2[TAG_ID2["H2"] = 42] = "H2";
      TAG_ID2[TAG_ID2["H3"] = 43] = "H3";
      TAG_ID2[TAG_ID2["H4"] = 44] = "H4";
      TAG_ID2[TAG_ID2["H5"] = 45] = "H5";
      TAG_ID2[TAG_ID2["H6"] = 46] = "H6";
      TAG_ID2[TAG_ID2["HEAD"] = 47] = "HEAD";
      TAG_ID2[TAG_ID2["HEADER"] = 48] = "HEADER";
      TAG_ID2[TAG_ID2["HGROUP"] = 49] = "HGROUP";
      TAG_ID2[TAG_ID2["HR"] = 50] = "HR";
      TAG_ID2[TAG_ID2["HTML"] = 51] = "HTML";
      TAG_ID2[TAG_ID2["I"] = 52] = "I";
      TAG_ID2[TAG_ID2["IMG"] = 53] = "IMG";
      TAG_ID2[TAG_ID2["IMAGE"] = 54] = "IMAGE";
      TAG_ID2[TAG_ID2["INPUT"] = 55] = "INPUT";
      TAG_ID2[TAG_ID2["IFRAME"] = 56] = "IFRAME";
      TAG_ID2[TAG_ID2["KEYGEN"] = 57] = "KEYGEN";
      TAG_ID2[TAG_ID2["LABEL"] = 58] = "LABEL";
      TAG_ID2[TAG_ID2["LI"] = 59] = "LI";
      TAG_ID2[TAG_ID2["LINK"] = 60] = "LINK";
      TAG_ID2[TAG_ID2["LISTING"] = 61] = "LISTING";
      TAG_ID2[TAG_ID2["MAIN"] = 62] = "MAIN";
      TAG_ID2[TAG_ID2["MALIGNMARK"] = 63] = "MALIGNMARK";
      TAG_ID2[TAG_ID2["MARQUEE"] = 64] = "MARQUEE";
      TAG_ID2[TAG_ID2["MATH"] = 65] = "MATH";
      TAG_ID2[TAG_ID2["MENU"] = 66] = "MENU";
      TAG_ID2[TAG_ID2["META"] = 67] = "META";
      TAG_ID2[TAG_ID2["MGLYPH"] = 68] = "MGLYPH";
      TAG_ID2[TAG_ID2["MI"] = 69] = "MI";
      TAG_ID2[TAG_ID2["MO"] = 70] = "MO";
      TAG_ID2[TAG_ID2["MN"] = 71] = "MN";
      TAG_ID2[TAG_ID2["MS"] = 72] = "MS";
      TAG_ID2[TAG_ID2["MTEXT"] = 73] = "MTEXT";
      TAG_ID2[TAG_ID2["NAV"] = 74] = "NAV";
      TAG_ID2[TAG_ID2["NOBR"] = 75] = "NOBR";
      TAG_ID2[TAG_ID2["NOFRAMES"] = 76] = "NOFRAMES";
      TAG_ID2[TAG_ID2["NOEMBED"] = 77] = "NOEMBED";
      TAG_ID2[TAG_ID2["NOSCRIPT"] = 78] = "NOSCRIPT";
      TAG_ID2[TAG_ID2["OBJECT"] = 79] = "OBJECT";
      TAG_ID2[TAG_ID2["OL"] = 80] = "OL";
      TAG_ID2[TAG_ID2["OPTGROUP"] = 81] = "OPTGROUP";
      TAG_ID2[TAG_ID2["OPTION"] = 82] = "OPTION";
      TAG_ID2[TAG_ID2["P"] = 83] = "P";
      TAG_ID2[TAG_ID2["PARAM"] = 84] = "PARAM";
      TAG_ID2[TAG_ID2["PLAINTEXT"] = 85] = "PLAINTEXT";
      TAG_ID2[TAG_ID2["PRE"] = 86] = "PRE";
      TAG_ID2[TAG_ID2["RB"] = 87] = "RB";
      TAG_ID2[TAG_ID2["RP"] = 88] = "RP";
      TAG_ID2[TAG_ID2["RT"] = 89] = "RT";
      TAG_ID2[TAG_ID2["RTC"] = 90] = "RTC";
      TAG_ID2[TAG_ID2["RUBY"] = 91] = "RUBY";
      TAG_ID2[TAG_ID2["S"] = 92] = "S";
      TAG_ID2[TAG_ID2["SCRIPT"] = 93] = "SCRIPT";
      TAG_ID2[TAG_ID2["SEARCH"] = 94] = "SEARCH";
      TAG_ID2[TAG_ID2["SECTION"] = 95] = "SECTION";
      TAG_ID2[TAG_ID2["SELECT"] = 96] = "SELECT";
      TAG_ID2[TAG_ID2["SOURCE"] = 97] = "SOURCE";
      TAG_ID2[TAG_ID2["SMALL"] = 98] = "SMALL";
      TAG_ID2[TAG_ID2["SPAN"] = 99] = "SPAN";
      TAG_ID2[TAG_ID2["STRIKE"] = 100] = "STRIKE";
      TAG_ID2[TAG_ID2["STRONG"] = 101] = "STRONG";
      TAG_ID2[TAG_ID2["STYLE"] = 102] = "STYLE";
      TAG_ID2[TAG_ID2["SUB"] = 103] = "SUB";
      TAG_ID2[TAG_ID2["SUMMARY"] = 104] = "SUMMARY";
      TAG_ID2[TAG_ID2["SUP"] = 105] = "SUP";
      TAG_ID2[TAG_ID2["TABLE"] = 106] = "TABLE";
      TAG_ID2[TAG_ID2["TBODY"] = 107] = "TBODY";
      TAG_ID2[TAG_ID2["TEMPLATE"] = 108] = "TEMPLATE";
      TAG_ID2[TAG_ID2["TEXTAREA"] = 109] = "TEXTAREA";
      TAG_ID2[TAG_ID2["TFOOT"] = 110] = "TFOOT";
      TAG_ID2[TAG_ID2["TD"] = 111] = "TD";
      TAG_ID2[TAG_ID2["TH"] = 112] = "TH";
      TAG_ID2[TAG_ID2["THEAD"] = 113] = "THEAD";
      TAG_ID2[TAG_ID2["TITLE"] = 114] = "TITLE";
      TAG_ID2[TAG_ID2["TR"] = 115] = "TR";
      TAG_ID2[TAG_ID2["TRACK"] = 116] = "TRACK";
      TAG_ID2[TAG_ID2["TT"] = 117] = "TT";
      TAG_ID2[TAG_ID2["U"] = 118] = "U";
      TAG_ID2[TAG_ID2["UL"] = 119] = "UL";
      TAG_ID2[TAG_ID2["SVG"] = 120] = "SVG";
      TAG_ID2[TAG_ID2["VAR"] = 121] = "VAR";
      TAG_ID2[TAG_ID2["WBR"] = 122] = "WBR";
      TAG_ID2[TAG_ID2["XMP"] = 123] = "XMP";
    })(TAG_ID || (TAG_ID = {}));
    TAG_NAME_TO_ID = /* @__PURE__ */ new Map([
      [TAG_NAMES.A, TAG_ID.A],
      [TAG_NAMES.ADDRESS, TAG_ID.ADDRESS],
      [TAG_NAMES.ANNOTATION_XML, TAG_ID.ANNOTATION_XML],
      [TAG_NAMES.APPLET, TAG_ID.APPLET],
      [TAG_NAMES.AREA, TAG_ID.AREA],
      [TAG_NAMES.ARTICLE, TAG_ID.ARTICLE],
      [TAG_NAMES.ASIDE, TAG_ID.ASIDE],
      [TAG_NAMES.B, TAG_ID.B],
      [TAG_NAMES.BASE, TAG_ID.BASE],
      [TAG_NAMES.BASEFONT, TAG_ID.BASEFONT],
      [TAG_NAMES.BGSOUND, TAG_ID.BGSOUND],
      [TAG_NAMES.BIG, TAG_ID.BIG],
      [TAG_NAMES.BLOCKQUOTE, TAG_ID.BLOCKQUOTE],
      [TAG_NAMES.BODY, TAG_ID.BODY],
      [TAG_NAMES.BR, TAG_ID.BR],
      [TAG_NAMES.BUTTON, TAG_ID.BUTTON],
      [TAG_NAMES.CAPTION, TAG_ID.CAPTION],
      [TAG_NAMES.CENTER, TAG_ID.CENTER],
      [TAG_NAMES.CODE, TAG_ID.CODE],
      [TAG_NAMES.COL, TAG_ID.COL],
      [TAG_NAMES.COLGROUP, TAG_ID.COLGROUP],
      [TAG_NAMES.DD, TAG_ID.DD],
      [TAG_NAMES.DESC, TAG_ID.DESC],
      [TAG_NAMES.DETAILS, TAG_ID.DETAILS],
      [TAG_NAMES.DIALOG, TAG_ID.DIALOG],
      [TAG_NAMES.DIR, TAG_ID.DIR],
      [TAG_NAMES.DIV, TAG_ID.DIV],
      [TAG_NAMES.DL, TAG_ID.DL],
      [TAG_NAMES.DT, TAG_ID.DT],
      [TAG_NAMES.EM, TAG_ID.EM],
      [TAG_NAMES.EMBED, TAG_ID.EMBED],
      [TAG_NAMES.FIELDSET, TAG_ID.FIELDSET],
      [TAG_NAMES.FIGCAPTION, TAG_ID.FIGCAPTION],
      [TAG_NAMES.FIGURE, TAG_ID.FIGURE],
      [TAG_NAMES.FONT, TAG_ID.FONT],
      [TAG_NAMES.FOOTER, TAG_ID.FOOTER],
      [TAG_NAMES.FOREIGN_OBJECT, TAG_ID.FOREIGN_OBJECT],
      [TAG_NAMES.FORM, TAG_ID.FORM],
      [TAG_NAMES.FRAME, TAG_ID.FRAME],
      [TAG_NAMES.FRAMESET, TAG_ID.FRAMESET],
      [TAG_NAMES.H1, TAG_ID.H1],
      [TAG_NAMES.H2, TAG_ID.H2],
      [TAG_NAMES.H3, TAG_ID.H3],
      [TAG_NAMES.H4, TAG_ID.H4],
      [TAG_NAMES.H5, TAG_ID.H5],
      [TAG_NAMES.H6, TAG_ID.H6],
      [TAG_NAMES.HEAD, TAG_ID.HEAD],
      [TAG_NAMES.HEADER, TAG_ID.HEADER],
      [TAG_NAMES.HGROUP, TAG_ID.HGROUP],
      [TAG_NAMES.HR, TAG_ID.HR],
      [TAG_NAMES.HTML, TAG_ID.HTML],
      [TAG_NAMES.I, TAG_ID.I],
      [TAG_NAMES.IMG, TAG_ID.IMG],
      [TAG_NAMES.IMAGE, TAG_ID.IMAGE],
      [TAG_NAMES.INPUT, TAG_ID.INPUT],
      [TAG_NAMES.IFRAME, TAG_ID.IFRAME],
      [TAG_NAMES.KEYGEN, TAG_ID.KEYGEN],
      [TAG_NAMES.LABEL, TAG_ID.LABEL],
      [TAG_NAMES.LI, TAG_ID.LI],
      [TAG_NAMES.LINK, TAG_ID.LINK],
      [TAG_NAMES.LISTING, TAG_ID.LISTING],
      [TAG_NAMES.MAIN, TAG_ID.MAIN],
      [TAG_NAMES.MALIGNMARK, TAG_ID.MALIGNMARK],
      [TAG_NAMES.MARQUEE, TAG_ID.MARQUEE],
      [TAG_NAMES.MATH, TAG_ID.MATH],
      [TAG_NAMES.MENU, TAG_ID.MENU],
      [TAG_NAMES.META, TAG_ID.META],
      [TAG_NAMES.MGLYPH, TAG_ID.MGLYPH],
      [TAG_NAMES.MI, TAG_ID.MI],
      [TAG_NAMES.MO, TAG_ID.MO],
      [TAG_NAMES.MN, TAG_ID.MN],
      [TAG_NAMES.MS, TAG_ID.MS],
      [TAG_NAMES.MTEXT, TAG_ID.MTEXT],
      [TAG_NAMES.NAV, TAG_ID.NAV],
      [TAG_NAMES.NOBR, TAG_ID.NOBR],
      [TAG_NAMES.NOFRAMES, TAG_ID.NOFRAMES],
      [TAG_NAMES.NOEMBED, TAG_ID.NOEMBED],
      [TAG_NAMES.NOSCRIPT, TAG_ID.NOSCRIPT],
      [TAG_NAMES.OBJECT, TAG_ID.OBJECT],
      [TAG_NAMES.OL, TAG_ID.OL],
      [TAG_NAMES.OPTGROUP, TAG_ID.OPTGROUP],
      [TAG_NAMES.OPTION, TAG_ID.OPTION],
      [TAG_NAMES.P, TAG_ID.P],
      [TAG_NAMES.PARAM, TAG_ID.PARAM],
      [TAG_NAMES.PLAINTEXT, TAG_ID.PLAINTEXT],
      [TAG_NAMES.PRE, TAG_ID.PRE],
      [TAG_NAMES.RB, TAG_ID.RB],
      [TAG_NAMES.RP, TAG_ID.RP],
      [TAG_NAMES.RT, TAG_ID.RT],
      [TAG_NAMES.RTC, TAG_ID.RTC],
      [TAG_NAMES.RUBY, TAG_ID.RUBY],
      [TAG_NAMES.S, TAG_ID.S],
      [TAG_NAMES.SCRIPT, TAG_ID.SCRIPT],
      [TAG_NAMES.SEARCH, TAG_ID.SEARCH],
      [TAG_NAMES.SECTION, TAG_ID.SECTION],
      [TAG_NAMES.SELECT, TAG_ID.SELECT],
      [TAG_NAMES.SOURCE, TAG_ID.SOURCE],
      [TAG_NAMES.SMALL, TAG_ID.SMALL],
      [TAG_NAMES.SPAN, TAG_ID.SPAN],
      [TAG_NAMES.STRIKE, TAG_ID.STRIKE],
      [TAG_NAMES.STRONG, TAG_ID.STRONG],
      [TAG_NAMES.STYLE, TAG_ID.STYLE],
      [TAG_NAMES.SUB, TAG_ID.SUB],
      [TAG_NAMES.SUMMARY, TAG_ID.SUMMARY],
      [TAG_NAMES.SUP, TAG_ID.SUP],
      [TAG_NAMES.TABLE, TAG_ID.TABLE],
      [TAG_NAMES.TBODY, TAG_ID.TBODY],
      [TAG_NAMES.TEMPLATE, TAG_ID.TEMPLATE],
      [TAG_NAMES.TEXTAREA, TAG_ID.TEXTAREA],
      [TAG_NAMES.TFOOT, TAG_ID.TFOOT],
      [TAG_NAMES.TD, TAG_ID.TD],
      [TAG_NAMES.TH, TAG_ID.TH],
      [TAG_NAMES.THEAD, TAG_ID.THEAD],
      [TAG_NAMES.TITLE, TAG_ID.TITLE],
      [TAG_NAMES.TR, TAG_ID.TR],
      [TAG_NAMES.TRACK, TAG_ID.TRACK],
      [TAG_NAMES.TT, TAG_ID.TT],
      [TAG_NAMES.U, TAG_ID.U],
      [TAG_NAMES.UL, TAG_ID.UL],
      [TAG_NAMES.SVG, TAG_ID.SVG],
      [TAG_NAMES.VAR, TAG_ID.VAR],
      [TAG_NAMES.WBR, TAG_ID.WBR],
      [TAG_NAMES.XMP, TAG_ID.XMP]
    ]);
    $ = TAG_ID;
    SPECIAL_ELEMENTS = {
      [NS.HTML]: /* @__PURE__ */ new Set([
        $.ADDRESS,
        $.APPLET,
        $.AREA,
        $.ARTICLE,
        $.ASIDE,
        $.BASE,
        $.BASEFONT,
        $.BGSOUND,
        $.BLOCKQUOTE,
        $.BODY,
        $.BR,
        $.BUTTON,
        $.CAPTION,
        $.CENTER,
        $.COL,
        $.COLGROUP,
        $.DD,
        $.DETAILS,
        $.DIR,
        $.DIV,
        $.DL,
        $.DT,
        $.EMBED,
        $.FIELDSET,
        $.FIGCAPTION,
        $.FIGURE,
        $.FOOTER,
        $.FORM,
        $.FRAME,
        $.FRAMESET,
        $.H1,
        $.H2,
        $.H3,
        $.H4,
        $.H5,
        $.H6,
        $.HEAD,
        $.HEADER,
        $.HGROUP,
        $.HR,
        $.HTML,
        $.IFRAME,
        $.IMG,
        $.INPUT,
        $.LI,
        $.LINK,
        $.LISTING,
        $.MAIN,
        $.MARQUEE,
        $.MENU,
        $.META,
        $.NAV,
        $.NOEMBED,
        $.NOFRAMES,
        $.NOSCRIPT,
        $.OBJECT,
        $.OL,
        $.P,
        $.PARAM,
        $.PLAINTEXT,
        $.PRE,
        $.SCRIPT,
        $.SECTION,
        $.SELECT,
        $.SOURCE,
        $.STYLE,
        $.SUMMARY,
        $.TABLE,
        $.TBODY,
        $.TD,
        $.TEMPLATE,
        $.TEXTAREA,
        $.TFOOT,
        $.TH,
        $.THEAD,
        $.TITLE,
        $.TR,
        $.TRACK,
        $.UL,
        $.WBR,
        $.XMP
      ]),
      [NS.MATHML]: /* @__PURE__ */ new Set([$.MI, $.MO, $.MN, $.MS, $.MTEXT, $.ANNOTATION_XML]),
      [NS.SVG]: /* @__PURE__ */ new Set([$.TITLE, $.FOREIGN_OBJECT, $.DESC]),
      [NS.XLINK]: /* @__PURE__ */ new Set(),
      [NS.XML]: /* @__PURE__ */ new Set(),
      [NS.XMLNS]: /* @__PURE__ */ new Set()
    };
    NUMBERED_HEADERS = /* @__PURE__ */ new Set([$.H1, $.H2, $.H3, $.H4, $.H5, $.H6]);
    UNESCAPED_TEXT = /* @__PURE__ */ new Set([
      TAG_NAMES.STYLE,
      TAG_NAMES.SCRIPT,
      TAG_NAMES.XMP,
      TAG_NAMES.IFRAME,
      TAG_NAMES.NOEMBED,
      TAG_NAMES.NOFRAMES,
      TAG_NAMES.PLAINTEXT
    ]);
  }
});

// ../../node_modules/parse5/dist/tokenizer/index.js
function isAsciiDigit(cp) {
  return cp >= CODE_POINTS.DIGIT_0 && cp <= CODE_POINTS.DIGIT_9;
}
function isAsciiUpper(cp) {
  return cp >= CODE_POINTS.LATIN_CAPITAL_A && cp <= CODE_POINTS.LATIN_CAPITAL_Z;
}
function isAsciiLower(cp) {
  return cp >= CODE_POINTS.LATIN_SMALL_A && cp <= CODE_POINTS.LATIN_SMALL_Z;
}
function isAsciiLetter(cp) {
  return isAsciiLower(cp) || isAsciiUpper(cp);
}
function isAsciiAlphaNumeric2(cp) {
  return isAsciiLetter(cp) || isAsciiDigit(cp);
}
function toAsciiLower(cp) {
  return cp + 32;
}
function isWhitespace(cp) {
  return cp === CODE_POINTS.SPACE || cp === CODE_POINTS.LINE_FEED || cp === CODE_POINTS.TABULATION || cp === CODE_POINTS.FORM_FEED;
}
function isScriptDataDoubleEscapeSequenceEnd(cp) {
  return isWhitespace(cp) || cp === CODE_POINTS.SOLIDUS || cp === CODE_POINTS.GREATER_THAN_SIGN;
}
function getErrorForNumericCharacterReference(code) {
  if (code === CODE_POINTS.NULL) {
    return ERR.nullCharacterReference;
  } else if (code > 1114111) {
    return ERR.characterReferenceOutsideUnicodeRange;
  } else if (isSurrogate(code)) {
    return ERR.surrogateCharacterReference;
  } else if (isUndefinedCodePoint(code)) {
    return ERR.noncharacterCharacterReference;
  } else if (isControlCodePoint(code) || code === CODE_POINTS.CARRIAGE_RETURN) {
    return ERR.controlCharacterReference;
  }
  return null;
}
var State, TokenizerMode, Tokenizer;
var init_tokenizer = __esm({
  "../../node_modules/parse5/dist/tokenizer/index.js"() {
    init_preprocessor();
    init_unicode();
    init_token();
    init_decode();
    init_error_codes();
    init_html();
    (function(State2) {
      State2[State2["DATA"] = 0] = "DATA";
      State2[State2["RCDATA"] = 1] = "RCDATA";
      State2[State2["RAWTEXT"] = 2] = "RAWTEXT";
      State2[State2["SCRIPT_DATA"] = 3] = "SCRIPT_DATA";
      State2[State2["PLAINTEXT"] = 4] = "PLAINTEXT";
      State2[State2["TAG_OPEN"] = 5] = "TAG_OPEN";
      State2[State2["END_TAG_OPEN"] = 6] = "END_TAG_OPEN";
      State2[State2["TAG_NAME"] = 7] = "TAG_NAME";
      State2[State2["RCDATA_LESS_THAN_SIGN"] = 8] = "RCDATA_LESS_THAN_SIGN";
      State2[State2["RCDATA_END_TAG_OPEN"] = 9] = "RCDATA_END_TAG_OPEN";
      State2[State2["RCDATA_END_TAG_NAME"] = 10] = "RCDATA_END_TAG_NAME";
      State2[State2["RAWTEXT_LESS_THAN_SIGN"] = 11] = "RAWTEXT_LESS_THAN_SIGN";
      State2[State2["RAWTEXT_END_TAG_OPEN"] = 12] = "RAWTEXT_END_TAG_OPEN";
      State2[State2["RAWTEXT_END_TAG_NAME"] = 13] = "RAWTEXT_END_TAG_NAME";
      State2[State2["SCRIPT_DATA_LESS_THAN_SIGN"] = 14] = "SCRIPT_DATA_LESS_THAN_SIGN";
      State2[State2["SCRIPT_DATA_END_TAG_OPEN"] = 15] = "SCRIPT_DATA_END_TAG_OPEN";
      State2[State2["SCRIPT_DATA_END_TAG_NAME"] = 16] = "SCRIPT_DATA_END_TAG_NAME";
      State2[State2["SCRIPT_DATA_ESCAPE_START"] = 17] = "SCRIPT_DATA_ESCAPE_START";
      State2[State2["SCRIPT_DATA_ESCAPE_START_DASH"] = 18] = "SCRIPT_DATA_ESCAPE_START_DASH";
      State2[State2["SCRIPT_DATA_ESCAPED"] = 19] = "SCRIPT_DATA_ESCAPED";
      State2[State2["SCRIPT_DATA_ESCAPED_DASH"] = 20] = "SCRIPT_DATA_ESCAPED_DASH";
      State2[State2["SCRIPT_DATA_ESCAPED_DASH_DASH"] = 21] = "SCRIPT_DATA_ESCAPED_DASH_DASH";
      State2[State2["SCRIPT_DATA_ESCAPED_LESS_THAN_SIGN"] = 22] = "SCRIPT_DATA_ESCAPED_LESS_THAN_SIGN";
      State2[State2["SCRIPT_DATA_ESCAPED_END_TAG_OPEN"] = 23] = "SCRIPT_DATA_ESCAPED_END_TAG_OPEN";
      State2[State2["SCRIPT_DATA_ESCAPED_END_TAG_NAME"] = 24] = "SCRIPT_DATA_ESCAPED_END_TAG_NAME";
      State2[State2["SCRIPT_DATA_DOUBLE_ESCAPE_START"] = 25] = "SCRIPT_DATA_DOUBLE_ESCAPE_START";
      State2[State2["SCRIPT_DATA_DOUBLE_ESCAPED"] = 26] = "SCRIPT_DATA_DOUBLE_ESCAPED";
      State2[State2["SCRIPT_DATA_DOUBLE_ESCAPED_DASH"] = 27] = "SCRIPT_DATA_DOUBLE_ESCAPED_DASH";
      State2[State2["SCRIPT_DATA_DOUBLE_ESCAPED_DASH_DASH"] = 28] = "SCRIPT_DATA_DOUBLE_ESCAPED_DASH_DASH";
      State2[State2["SCRIPT_DATA_DOUBLE_ESCAPED_LESS_THAN_SIGN"] = 29] = "SCRIPT_DATA_DOUBLE_ESCAPED_LESS_THAN_SIGN";
      State2[State2["SCRIPT_DATA_DOUBLE_ESCAPE_END"] = 30] = "SCRIPT_DATA_DOUBLE_ESCAPE_END";
      State2[State2["BEFORE_ATTRIBUTE_NAME"] = 31] = "BEFORE_ATTRIBUTE_NAME";
      State2[State2["ATTRIBUTE_NAME"] = 32] = "ATTRIBUTE_NAME";
      State2[State2["AFTER_ATTRIBUTE_NAME"] = 33] = "AFTER_ATTRIBUTE_NAME";
      State2[State2["BEFORE_ATTRIBUTE_VALUE"] = 34] = "BEFORE_ATTRIBUTE_VALUE";
      State2[State2["ATTRIBUTE_VALUE_DOUBLE_QUOTED"] = 35] = "ATTRIBUTE_VALUE_DOUBLE_QUOTED";
      State2[State2["ATTRIBUTE_VALUE_SINGLE_QUOTED"] = 36] = "ATTRIBUTE_VALUE_SINGLE_QUOTED";
      State2[State2["ATTRIBUTE_VALUE_UNQUOTED"] = 37] = "ATTRIBUTE_VALUE_UNQUOTED";
      State2[State2["AFTER_ATTRIBUTE_VALUE_QUOTED"] = 38] = "AFTER_ATTRIBUTE_VALUE_QUOTED";
      State2[State2["SELF_CLOSING_START_TAG"] = 39] = "SELF_CLOSING_START_TAG";
      State2[State2["BOGUS_COMMENT"] = 40] = "BOGUS_COMMENT";
      State2[State2["MARKUP_DECLARATION_OPEN"] = 41] = "MARKUP_DECLARATION_OPEN";
      State2[State2["COMMENT_START"] = 42] = "COMMENT_START";
      State2[State2["COMMENT_START_DASH"] = 43] = "COMMENT_START_DASH";
      State2[State2["COMMENT"] = 44] = "COMMENT";
      State2[State2["COMMENT_LESS_THAN_SIGN"] = 45] = "COMMENT_LESS_THAN_SIGN";
      State2[State2["COMMENT_LESS_THAN_SIGN_BANG"] = 46] = "COMMENT_LESS_THAN_SIGN_BANG";
      State2[State2["COMMENT_LESS_THAN_SIGN_BANG_DASH"] = 47] = "COMMENT_LESS_THAN_SIGN_BANG_DASH";
      State2[State2["COMMENT_LESS_THAN_SIGN_BANG_DASH_DASH"] = 48] = "COMMENT_LESS_THAN_SIGN_BANG_DASH_DASH";
      State2[State2["COMMENT_END_DASH"] = 49] = "COMMENT_END_DASH";
      State2[State2["COMMENT_END"] = 50] = "COMMENT_END";
      State2[State2["COMMENT_END_BANG"] = 51] = "COMMENT_END_BANG";
      State2[State2["DOCTYPE"] = 52] = "DOCTYPE";
      State2[State2["BEFORE_DOCTYPE_NAME"] = 53] = "BEFORE_DOCTYPE_NAME";
      State2[State2["DOCTYPE_NAME"] = 54] = "DOCTYPE_NAME";
      State2[State2["AFTER_DOCTYPE_NAME"] = 55] = "AFTER_DOCTYPE_NAME";
      State2[State2["AFTER_DOCTYPE_PUBLIC_KEYWORD"] = 56] = "AFTER_DOCTYPE_PUBLIC_KEYWORD";
      State2[State2["BEFORE_DOCTYPE_PUBLIC_IDENTIFIER"] = 57] = "BEFORE_DOCTYPE_PUBLIC_IDENTIFIER";
      State2[State2["DOCTYPE_PUBLIC_IDENTIFIER_DOUBLE_QUOTED"] = 58] = "DOCTYPE_PUBLIC_IDENTIFIER_DOUBLE_QUOTED";
      State2[State2["DOCTYPE_PUBLIC_IDENTIFIER_SINGLE_QUOTED"] = 59] = "DOCTYPE_PUBLIC_IDENTIFIER_SINGLE_QUOTED";
      State2[State2["AFTER_DOCTYPE_PUBLIC_IDENTIFIER"] = 60] = "AFTER_DOCTYPE_PUBLIC_IDENTIFIER";
      State2[State2["BETWEEN_DOCTYPE_PUBLIC_AND_SYSTEM_IDENTIFIERS"] = 61] = "BETWEEN_DOCTYPE_PUBLIC_AND_SYSTEM_IDENTIFIERS";
      State2[State2["AFTER_DOCTYPE_SYSTEM_KEYWORD"] = 62] = "AFTER_DOCTYPE_SYSTEM_KEYWORD";
      State2[State2["BEFORE_DOCTYPE_SYSTEM_IDENTIFIER"] = 63] = "BEFORE_DOCTYPE_SYSTEM_IDENTIFIER";
      State2[State2["DOCTYPE_SYSTEM_IDENTIFIER_DOUBLE_QUOTED"] = 64] = "DOCTYPE_SYSTEM_IDENTIFIER_DOUBLE_QUOTED";
      State2[State2["DOCTYPE_SYSTEM_IDENTIFIER_SINGLE_QUOTED"] = 65] = "DOCTYPE_SYSTEM_IDENTIFIER_SINGLE_QUOTED";
      State2[State2["AFTER_DOCTYPE_SYSTEM_IDENTIFIER"] = 66] = "AFTER_DOCTYPE_SYSTEM_IDENTIFIER";
      State2[State2["BOGUS_DOCTYPE"] = 67] = "BOGUS_DOCTYPE";
      State2[State2["CDATA_SECTION"] = 68] = "CDATA_SECTION";
      State2[State2["CDATA_SECTION_BRACKET"] = 69] = "CDATA_SECTION_BRACKET";
      State2[State2["CDATA_SECTION_END"] = 70] = "CDATA_SECTION_END";
      State2[State2["CHARACTER_REFERENCE"] = 71] = "CHARACTER_REFERENCE";
      State2[State2["AMBIGUOUS_AMPERSAND"] = 72] = "AMBIGUOUS_AMPERSAND";
    })(State || (State = {}));
    TokenizerMode = {
      DATA: State.DATA,
      RCDATA: State.RCDATA,
      RAWTEXT: State.RAWTEXT,
      SCRIPT_DATA: State.SCRIPT_DATA,
      PLAINTEXT: State.PLAINTEXT,
      CDATA_SECTION: State.CDATA_SECTION
    };
    Tokenizer = class {
      constructor(options, handler) {
        this.options = options;
        this.handler = handler;
        this.paused = false;
        this.inLoop = false;
        this.inForeignNode = false;
        this.lastStartTagName = "";
        this.active = false;
        this.state = State.DATA;
        this.returnState = State.DATA;
        this.entityStartPos = 0;
        this.consumedAfterSnapshot = -1;
        this.currentCharacterToken = null;
        this.currentToken = null;
        this.currentAttr = { name: "", value: "" };
        this.preprocessor = new Preprocessor(handler);
        this.currentLocation = this.getCurrentLocation(-1);
        this.entityDecoder = new EntityDecoder(htmlDecodeTree, (cp, consumed) => {
          this.preprocessor.pos = this.entityStartPos + consumed - 1;
          this._flushCodePointConsumedAsCharacterReference(cp);
        }, handler.onParseError ? {
          missingSemicolonAfterCharacterReference: () => {
            this._err(ERR.missingSemicolonAfterCharacterReference, 1);
          },
          absenceOfDigitsInNumericCharacterReference: (consumed) => {
            this._err(ERR.absenceOfDigitsInNumericCharacterReference, this.entityStartPos - this.preprocessor.pos + consumed);
          },
          validateNumericCharacterReference: (code) => {
            const error = getErrorForNumericCharacterReference(code);
            if (error)
              this._err(error, 1);
          }
        } : void 0);
      }
      //Errors
      _err(code, cpOffset = 0) {
        var _a, _b;
        (_b = (_a = this.handler).onParseError) === null || _b === void 0 ? void 0 : _b.call(_a, this.preprocessor.getError(code, cpOffset));
      }
      // NOTE: `offset` may never run across line boundaries.
      getCurrentLocation(offset) {
        if (!this.options.sourceCodeLocationInfo) {
          return null;
        }
        return {
          startLine: this.preprocessor.line,
          startCol: this.preprocessor.col - offset,
          startOffset: this.preprocessor.offset - offset,
          endLine: -1,
          endCol: -1,
          endOffset: -1
        };
      }
      _runParsingLoop() {
        if (this.inLoop)
          return;
        this.inLoop = true;
        while (this.active && !this.paused) {
          this.consumedAfterSnapshot = 0;
          const cp = this._consume();
          if (!this._ensureHibernation()) {
            this._callState(cp);
          }
        }
        this.inLoop = false;
      }
      //API
      pause() {
        this.paused = true;
      }
      resume(writeCallback) {
        if (!this.paused) {
          throw new Error("Parser was already resumed");
        }
        this.paused = false;
        if (this.inLoop)
          return;
        this._runParsingLoop();
        if (!this.paused) {
          writeCallback === null || writeCallback === void 0 ? void 0 : writeCallback();
        }
      }
      write(chunk, isLastChunk, writeCallback) {
        this.active = true;
        this.preprocessor.write(chunk, isLastChunk);
        this._runParsingLoop();
        if (!this.paused) {
          writeCallback === null || writeCallback === void 0 ? void 0 : writeCallback();
        }
      }
      insertHtmlAtCurrentPos(chunk) {
        this.active = true;
        this.preprocessor.insertHtmlAtCurrentPos(chunk);
        this._runParsingLoop();
      }
      //Hibernation
      _ensureHibernation() {
        if (this.preprocessor.endOfChunkHit) {
          this.preprocessor.retreat(this.consumedAfterSnapshot);
          this.consumedAfterSnapshot = 0;
          this.active = false;
          return true;
        }
        return false;
      }
      //Consumption
      _consume() {
        this.consumedAfterSnapshot++;
        return this.preprocessor.advance();
      }
      _advanceBy(count) {
        this.consumedAfterSnapshot += count;
        for (let i = 0; i < count; i++) {
          this.preprocessor.advance();
        }
      }
      _consumeSequenceIfMatch(pattern, caseSensitive) {
        if (this.preprocessor.startsWith(pattern, caseSensitive)) {
          this._advanceBy(pattern.length - 1);
          return true;
        }
        return false;
      }
      //Token creation
      _createStartTagToken() {
        this.currentToken = {
          type: TokenType.START_TAG,
          tagName: "",
          tagID: TAG_ID.UNKNOWN,
          selfClosing: false,
          ackSelfClosing: false,
          attrs: [],
          location: this.getCurrentLocation(1)
        };
      }
      _createEndTagToken() {
        this.currentToken = {
          type: TokenType.END_TAG,
          tagName: "",
          tagID: TAG_ID.UNKNOWN,
          selfClosing: false,
          ackSelfClosing: false,
          attrs: [],
          location: this.getCurrentLocation(2)
        };
      }
      _createCommentToken(offset) {
        this.currentToken = {
          type: TokenType.COMMENT,
          data: "",
          location: this.getCurrentLocation(offset)
        };
      }
      _createDoctypeToken(initialName) {
        this.currentToken = {
          type: TokenType.DOCTYPE,
          name: initialName,
          forceQuirks: false,
          publicId: null,
          systemId: null,
          location: this.currentLocation
        };
      }
      _createCharacterToken(type, chars) {
        this.currentCharacterToken = {
          type,
          chars,
          location: this.currentLocation
        };
      }
      //Tag attributes
      _createAttr(attrNameFirstCh) {
        this.currentAttr = {
          name: attrNameFirstCh,
          value: ""
        };
        this.currentLocation = this.getCurrentLocation(0);
      }
      _leaveAttrName() {
        var _a;
        var _b;
        const token = this.currentToken;
        if (getTokenAttr(token, this.currentAttr.name) === null) {
          token.attrs.push(this.currentAttr);
          if (token.location && this.currentLocation) {
            const attrLocations = (_a = (_b = token.location).attrs) !== null && _a !== void 0 ? _a : _b.attrs = /* @__PURE__ */ Object.create(null);
            attrLocations[this.currentAttr.name] = this.currentLocation;
            this._leaveAttrValue();
          }
        } else {
          this._err(ERR.duplicateAttribute);
        }
      }
      _leaveAttrValue() {
        if (this.currentLocation) {
          this.currentLocation.endLine = this.preprocessor.line;
          this.currentLocation.endCol = this.preprocessor.col;
          this.currentLocation.endOffset = this.preprocessor.offset;
        }
      }
      //Token emission
      prepareToken(ct) {
        this._emitCurrentCharacterToken(ct.location);
        this.currentToken = null;
        if (ct.location) {
          ct.location.endLine = this.preprocessor.line;
          ct.location.endCol = this.preprocessor.col + 1;
          ct.location.endOffset = this.preprocessor.offset + 1;
        }
        this.currentLocation = this.getCurrentLocation(-1);
      }
      emitCurrentTagToken() {
        const ct = this.currentToken;
        this.prepareToken(ct);
        ct.tagID = getTagID(ct.tagName);
        if (ct.type === TokenType.START_TAG) {
          this.lastStartTagName = ct.tagName;
          this.handler.onStartTag(ct);
        } else {
          if (ct.attrs.length > 0) {
            this._err(ERR.endTagWithAttributes);
          }
          if (ct.selfClosing) {
            this._err(ERR.endTagWithTrailingSolidus);
          }
          this.handler.onEndTag(ct);
        }
        this.preprocessor.dropParsedChunk();
      }
      emitCurrentComment(ct) {
        this.prepareToken(ct);
        this.handler.onComment(ct);
        this.preprocessor.dropParsedChunk();
      }
      emitCurrentDoctype(ct) {
        this.prepareToken(ct);
        this.handler.onDoctype(ct);
        this.preprocessor.dropParsedChunk();
      }
      _emitCurrentCharacterToken(nextLocation) {
        if (this.currentCharacterToken) {
          if (nextLocation && this.currentCharacterToken.location) {
            this.currentCharacterToken.location.endLine = nextLocation.startLine;
            this.currentCharacterToken.location.endCol = nextLocation.startCol;
            this.currentCharacterToken.location.endOffset = nextLocation.startOffset;
          }
          switch (this.currentCharacterToken.type) {
            case TokenType.CHARACTER: {
              this.handler.onCharacter(this.currentCharacterToken);
              break;
            }
            case TokenType.NULL_CHARACTER: {
              this.handler.onNullCharacter(this.currentCharacterToken);
              break;
            }
            case TokenType.WHITESPACE_CHARACTER: {
              this.handler.onWhitespaceCharacter(this.currentCharacterToken);
              break;
            }
          }
          this.currentCharacterToken = null;
        }
      }
      _emitEOFToken() {
        const location = this.getCurrentLocation(0);
        if (location) {
          location.endLine = location.startLine;
          location.endCol = location.startCol;
          location.endOffset = location.startOffset;
        }
        this._emitCurrentCharacterToken(location);
        this.handler.onEof({ type: TokenType.EOF, location });
        this.active = false;
      }
      //Characters emission
      //OPTIMIZATION: The specification uses only one type of character token (one token per character).
      //This causes a huge memory overhead and a lot of unnecessary parser loops. parse5 uses 3 groups of characters.
      //If we have a sequence of characters that belong to the same group, the parser can process it
      //as a single solid character token.
      //So, there are 3 types of character tokens in parse5:
      //1)TokenType.NULL_CHARACTER - \u0000-character sequences (e.g. '\u0000\u0000\u0000')
      //2)TokenType.WHITESPACE_CHARACTER - any whitespace/new-line character sequences (e.g. '\n  \r\t   \f')
      //3)TokenType.CHARACTER - any character sequence which don't belong to groups 1 and 2 (e.g. 'abcdef1234@@#$%^')
      _appendCharToCurrentCharacterToken(type, ch) {
        if (this.currentCharacterToken) {
          if (this.currentCharacterToken.type === type) {
            this.currentCharacterToken.chars += ch;
            return;
          } else {
            this.currentLocation = this.getCurrentLocation(0);
            this._emitCurrentCharacterToken(this.currentLocation);
            this.preprocessor.dropParsedChunk();
          }
        }
        this._createCharacterToken(type, ch);
      }
      _emitCodePoint(cp) {
        const type = isWhitespace(cp) ? TokenType.WHITESPACE_CHARACTER : cp === CODE_POINTS.NULL ? TokenType.NULL_CHARACTER : TokenType.CHARACTER;
        this._appendCharToCurrentCharacterToken(type, cp < 65536 ? String.fromCharCode(cp) : String.fromCodePoint(cp));
      }
      //NOTE: used when we emit characters explicitly.
      //This is always for non-whitespace and non-null characters, which allows us to avoid additional checks.
      _emitChars(ch) {
        this._appendCharToCurrentCharacterToken(TokenType.CHARACTER, ch);
      }
      // Character reference helpers
      _startCharacterReference() {
        this.returnState = this.state;
        this.state = State.CHARACTER_REFERENCE;
        this.entityStartPos = this.preprocessor.pos;
        this.entityDecoder.startEntity(this._isCharacterReferenceInAttribute() ? DecodingMode.Attribute : DecodingMode.Legacy);
      }
      _isCharacterReferenceInAttribute() {
        return this.returnState === State.ATTRIBUTE_VALUE_DOUBLE_QUOTED || this.returnState === State.ATTRIBUTE_VALUE_SINGLE_QUOTED || this.returnState === State.ATTRIBUTE_VALUE_UNQUOTED;
      }
      _flushCodePointConsumedAsCharacterReference(cp) {
        if (this._isCharacterReferenceInAttribute()) {
          this.currentAttr.value += String.fromCodePoint(cp);
        } else {
          this._emitCodePoint(cp);
        }
      }
      // Calling states this way turns out to be much faster than any other approach.
      _callState(cp) {
        switch (this.state) {
          case State.DATA: {
            this._stateData(cp);
            break;
          }
          case State.RCDATA: {
            this._stateRcdata(cp);
            break;
          }
          case State.RAWTEXT: {
            this._stateRawtext(cp);
            break;
          }
          case State.SCRIPT_DATA: {
            this._stateScriptData(cp);
            break;
          }
          case State.PLAINTEXT: {
            this._statePlaintext(cp);
            break;
          }
          case State.TAG_OPEN: {
            this._stateTagOpen(cp);
            break;
          }
          case State.END_TAG_OPEN: {
            this._stateEndTagOpen(cp);
            break;
          }
          case State.TAG_NAME: {
            this._stateTagName(cp);
            break;
          }
          case State.RCDATA_LESS_THAN_SIGN: {
            this._stateRcdataLessThanSign(cp);
            break;
          }
          case State.RCDATA_END_TAG_OPEN: {
            this._stateRcdataEndTagOpen(cp);
            break;
          }
          case State.RCDATA_END_TAG_NAME: {
            this._stateRcdataEndTagName(cp);
            break;
          }
          case State.RAWTEXT_LESS_THAN_SIGN: {
            this._stateRawtextLessThanSign(cp);
            break;
          }
          case State.RAWTEXT_END_TAG_OPEN: {
            this._stateRawtextEndTagOpen(cp);
            break;
          }
          case State.RAWTEXT_END_TAG_NAME: {
            this._stateRawtextEndTagName(cp);
            break;
          }
          case State.SCRIPT_DATA_LESS_THAN_SIGN: {
            this._stateScriptDataLessThanSign(cp);
            break;
          }
          case State.SCRIPT_DATA_END_TAG_OPEN: {
            this._stateScriptDataEndTagOpen(cp);
            break;
          }
          case State.SCRIPT_DATA_END_TAG_NAME: {
            this._stateScriptDataEndTagName(cp);
            break;
          }
          case State.SCRIPT_DATA_ESCAPE_START: {
            this._stateScriptDataEscapeStart(cp);
            break;
          }
          case State.SCRIPT_DATA_ESCAPE_START_DASH: {
            this._stateScriptDataEscapeStartDash(cp);
            break;
          }
          case State.SCRIPT_DATA_ESCAPED: {
            this._stateScriptDataEscaped(cp);
            break;
          }
          case State.SCRIPT_DATA_ESCAPED_DASH: {
            this._stateScriptDataEscapedDash(cp);
            break;
          }
          case State.SCRIPT_DATA_ESCAPED_DASH_DASH: {
            this._stateScriptDataEscapedDashDash(cp);
            break;
          }
          case State.SCRIPT_DATA_ESCAPED_LESS_THAN_SIGN: {
            this._stateScriptDataEscapedLessThanSign(cp);
            break;
          }
          case State.SCRIPT_DATA_ESCAPED_END_TAG_OPEN: {
            this._stateScriptDataEscapedEndTagOpen(cp);
            break;
          }
          case State.SCRIPT_DATA_ESCAPED_END_TAG_NAME: {
            this._stateScriptDataEscapedEndTagName(cp);
            break;
          }
          case State.SCRIPT_DATA_DOUBLE_ESCAPE_START: {
            this._stateScriptDataDoubleEscapeStart(cp);
            break;
          }
          case State.SCRIPT_DATA_DOUBLE_ESCAPED: {
            this._stateScriptDataDoubleEscaped(cp);
            break;
          }
          case State.SCRIPT_DATA_DOUBLE_ESCAPED_DASH: {
            this._stateScriptDataDoubleEscapedDash(cp);
            break;
          }
          case State.SCRIPT_DATA_DOUBLE_ESCAPED_DASH_DASH: {
            this._stateScriptDataDoubleEscapedDashDash(cp);
            break;
          }
          case State.SCRIPT_DATA_DOUBLE_ESCAPED_LESS_THAN_SIGN: {
            this._stateScriptDataDoubleEscapedLessThanSign(cp);
            break;
          }
          case State.SCRIPT_DATA_DOUBLE_ESCAPE_END: {
            this._stateScriptDataDoubleEscapeEnd(cp);
            break;
          }
          case State.BEFORE_ATTRIBUTE_NAME: {
            this._stateBeforeAttributeName(cp);
            break;
          }
          case State.ATTRIBUTE_NAME: {
            this._stateAttributeName(cp);
            break;
          }
          case State.AFTER_ATTRIBUTE_NAME: {
            this._stateAfterAttributeName(cp);
            break;
          }
          case State.BEFORE_ATTRIBUTE_VALUE: {
            this._stateBeforeAttributeValue(cp);
            break;
          }
          case State.ATTRIBUTE_VALUE_DOUBLE_QUOTED: {
            this._stateAttributeValueDoubleQuoted(cp);
            break;
          }
          case State.ATTRIBUTE_VALUE_SINGLE_QUOTED: {
            this._stateAttributeValueSingleQuoted(cp);
            break;
          }
          case State.ATTRIBUTE_VALUE_UNQUOTED: {
            this._stateAttributeValueUnquoted(cp);
            break;
          }
          case State.AFTER_ATTRIBUTE_VALUE_QUOTED: {
            this._stateAfterAttributeValueQuoted(cp);
            break;
          }
          case State.SELF_CLOSING_START_TAG: {
            this._stateSelfClosingStartTag(cp);
            break;
          }
          case State.BOGUS_COMMENT: {
            this._stateBogusComment(cp);
            break;
          }
          case State.MARKUP_DECLARATION_OPEN: {
            this._stateMarkupDeclarationOpen(cp);
            break;
          }
          case State.COMMENT_START: {
            this._stateCommentStart(cp);
            break;
          }
          case State.COMMENT_START_DASH: {
            this._stateCommentStartDash(cp);
            break;
          }
          case State.COMMENT: {
            this._stateComment(cp);
            break;
          }
          case State.COMMENT_LESS_THAN_SIGN: {
            this._stateCommentLessThanSign(cp);
            break;
          }
          case State.COMMENT_LESS_THAN_SIGN_BANG: {
            this._stateCommentLessThanSignBang(cp);
            break;
          }
          case State.COMMENT_LESS_THAN_SIGN_BANG_DASH: {
            this._stateCommentLessThanSignBangDash(cp);
            break;
          }
          case State.COMMENT_LESS_THAN_SIGN_BANG_DASH_DASH: {
            this._stateCommentLessThanSignBangDashDash(cp);
            break;
          }
          case State.COMMENT_END_DASH: {
            this._stateCommentEndDash(cp);
            break;
          }
          case State.COMMENT_END: {
            this._stateCommentEnd(cp);
            break;
          }
          case State.COMMENT_END_BANG: {
            this._stateCommentEndBang(cp);
            break;
          }
          case State.DOCTYPE: {
            this._stateDoctype(cp);
            break;
          }
          case State.BEFORE_DOCTYPE_NAME: {
            this._stateBeforeDoctypeName(cp);
            break;
          }
          case State.DOCTYPE_NAME: {
            this._stateDoctypeName(cp);
            break;
          }
          case State.AFTER_DOCTYPE_NAME: {
            this._stateAfterDoctypeName(cp);
            break;
          }
          case State.AFTER_DOCTYPE_PUBLIC_KEYWORD: {
            this._stateAfterDoctypePublicKeyword(cp);
            break;
          }
          case State.BEFORE_DOCTYPE_PUBLIC_IDENTIFIER: {
            this._stateBeforeDoctypePublicIdentifier(cp);
            break;
          }
          case State.DOCTYPE_PUBLIC_IDENTIFIER_DOUBLE_QUOTED: {
            this._stateDoctypePublicIdentifierDoubleQuoted(cp);
            break;
          }
          case State.DOCTYPE_PUBLIC_IDENTIFIER_SINGLE_QUOTED: {
            this._stateDoctypePublicIdentifierSingleQuoted(cp);
            break;
          }
          case State.AFTER_DOCTYPE_PUBLIC_IDENTIFIER: {
            this._stateAfterDoctypePublicIdentifier(cp);
            break;
          }
          case State.BETWEEN_DOCTYPE_PUBLIC_AND_SYSTEM_IDENTIFIERS: {
            this._stateBetweenDoctypePublicAndSystemIdentifiers(cp);
            break;
          }
          case State.AFTER_DOCTYPE_SYSTEM_KEYWORD: {
            this._stateAfterDoctypeSystemKeyword(cp);
            break;
          }
          case State.BEFORE_DOCTYPE_SYSTEM_IDENTIFIER: {
            this._stateBeforeDoctypeSystemIdentifier(cp);
            break;
          }
          case State.DOCTYPE_SYSTEM_IDENTIFIER_DOUBLE_QUOTED: {
            this._stateDoctypeSystemIdentifierDoubleQuoted(cp);
            break;
          }
          case State.DOCTYPE_SYSTEM_IDENTIFIER_SINGLE_QUOTED: {
            this._stateDoctypeSystemIdentifierSingleQuoted(cp);
            break;
          }
          case State.AFTER_DOCTYPE_SYSTEM_IDENTIFIER: {
            this._stateAfterDoctypeSystemIdentifier(cp);
            break;
          }
          case State.BOGUS_DOCTYPE: {
            this._stateBogusDoctype(cp);
            break;
          }
          case State.CDATA_SECTION: {
            this._stateCdataSection(cp);
            break;
          }
          case State.CDATA_SECTION_BRACKET: {
            this._stateCdataSectionBracket(cp);
            break;
          }
          case State.CDATA_SECTION_END: {
            this._stateCdataSectionEnd(cp);
            break;
          }
          case State.CHARACTER_REFERENCE: {
            this._stateCharacterReference();
            break;
          }
          case State.AMBIGUOUS_AMPERSAND: {
            this._stateAmbiguousAmpersand(cp);
            break;
          }
          default: {
            throw new Error("Unknown state");
          }
        }
      }
      // State machine
      // Data state
      //------------------------------------------------------------------
      _stateData(cp) {
        switch (cp) {
          case CODE_POINTS.LESS_THAN_SIGN: {
            this.state = State.TAG_OPEN;
            break;
          }
          case CODE_POINTS.AMPERSAND: {
            this._startCharacterReference();
            break;
          }
          case CODE_POINTS.NULL: {
            this._err(ERR.unexpectedNullCharacter);
            this._emitCodePoint(cp);
            break;
          }
          case CODE_POINTS.EOF: {
            this._emitEOFToken();
            break;
          }
          default: {
            this._emitCodePoint(cp);
          }
        }
      }
      //  RCDATA state
      //------------------------------------------------------------------
      _stateRcdata(cp) {
        switch (cp) {
          case CODE_POINTS.AMPERSAND: {
            this._startCharacterReference();
            break;
          }
          case CODE_POINTS.LESS_THAN_SIGN: {
            this.state = State.RCDATA_LESS_THAN_SIGN;
            break;
          }
          case CODE_POINTS.NULL: {
            this._err(ERR.unexpectedNullCharacter);
            this._emitChars(REPLACEMENT_CHARACTER);
            break;
          }
          case CODE_POINTS.EOF: {
            this._emitEOFToken();
            break;
          }
          default: {
            this._emitCodePoint(cp);
          }
        }
      }
      // RAWTEXT state
      //------------------------------------------------------------------
      _stateRawtext(cp) {
        switch (cp) {
          case CODE_POINTS.LESS_THAN_SIGN: {
            this.state = State.RAWTEXT_LESS_THAN_SIGN;
            break;
          }
          case CODE_POINTS.NULL: {
            this._err(ERR.unexpectedNullCharacter);
            this._emitChars(REPLACEMENT_CHARACTER);
            break;
          }
          case CODE_POINTS.EOF: {
            this._emitEOFToken();
            break;
          }
          default: {
            this._emitCodePoint(cp);
          }
        }
      }
      // Script data state
      //------------------------------------------------------------------
      _stateScriptData(cp) {
        switch (cp) {
          case CODE_POINTS.LESS_THAN_SIGN: {
            this.state = State.SCRIPT_DATA_LESS_THAN_SIGN;
            break;
          }
          case CODE_POINTS.NULL: {
            this._err(ERR.unexpectedNullCharacter);
            this._emitChars(REPLACEMENT_CHARACTER);
            break;
          }
          case CODE_POINTS.EOF: {
            this._emitEOFToken();
            break;
          }
          default: {
            this._emitCodePoint(cp);
          }
        }
      }
      // PLAINTEXT state
      //------------------------------------------------------------------
      _statePlaintext(cp) {
        switch (cp) {
          case CODE_POINTS.NULL: {
            this._err(ERR.unexpectedNullCharacter);
            this._emitChars(REPLACEMENT_CHARACTER);
            break;
          }
          case CODE_POINTS.EOF: {
            this._emitEOFToken();
            break;
          }
          default: {
            this._emitCodePoint(cp);
          }
        }
      }
      // Tag open state
      //------------------------------------------------------------------
      _stateTagOpen(cp) {
        if (isAsciiLetter(cp)) {
          this._createStartTagToken();
          this.state = State.TAG_NAME;
          this._stateTagName(cp);
        } else
          switch (cp) {
            case CODE_POINTS.EXCLAMATION_MARK: {
              this.state = State.MARKUP_DECLARATION_OPEN;
              break;
            }
            case CODE_POINTS.SOLIDUS: {
              this.state = State.END_TAG_OPEN;
              break;
            }
            case CODE_POINTS.QUESTION_MARK: {
              this._err(ERR.unexpectedQuestionMarkInsteadOfTagName);
              this._createCommentToken(1);
              this.state = State.BOGUS_COMMENT;
              this._stateBogusComment(cp);
              break;
            }
            case CODE_POINTS.EOF: {
              this._err(ERR.eofBeforeTagName);
              this._emitChars("<");
              this._emitEOFToken();
              break;
            }
            default: {
              this._err(ERR.invalidFirstCharacterOfTagName);
              this._emitChars("<");
              this.state = State.DATA;
              this._stateData(cp);
            }
          }
      }
      // End tag open state
      //------------------------------------------------------------------
      _stateEndTagOpen(cp) {
        if (isAsciiLetter(cp)) {
          this._createEndTagToken();
          this.state = State.TAG_NAME;
          this._stateTagName(cp);
        } else
          switch (cp) {
            case CODE_POINTS.GREATER_THAN_SIGN: {
              this._err(ERR.missingEndTagName);
              this.state = State.DATA;
              break;
            }
            case CODE_POINTS.EOF: {
              this._err(ERR.eofBeforeTagName);
              this._emitChars("</");
              this._emitEOFToken();
              break;
            }
            default: {
              this._err(ERR.invalidFirstCharacterOfTagName);
              this._createCommentToken(2);
              this.state = State.BOGUS_COMMENT;
              this._stateBogusComment(cp);
            }
          }
      }
      // Tag name state
      //------------------------------------------------------------------
      _stateTagName(cp) {
        const token = this.currentToken;
        switch (cp) {
          case CODE_POINTS.SPACE:
          case CODE_POINTS.LINE_FEED:
          case CODE_POINTS.TABULATION:
          case CODE_POINTS.FORM_FEED: {
            this.state = State.BEFORE_ATTRIBUTE_NAME;
            break;
          }
          case CODE_POINTS.SOLIDUS: {
            this.state = State.SELF_CLOSING_START_TAG;
            break;
          }
          case CODE_POINTS.GREATER_THAN_SIGN: {
            this.state = State.DATA;
            this.emitCurrentTagToken();
            break;
          }
          case CODE_POINTS.NULL: {
            this._err(ERR.unexpectedNullCharacter);
            token.tagName += REPLACEMENT_CHARACTER;
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInTag);
            this._emitEOFToken();
            break;
          }
          default: {
            token.tagName += String.fromCodePoint(isAsciiUpper(cp) ? toAsciiLower(cp) : cp);
          }
        }
      }
      // RCDATA less-than sign state
      //------------------------------------------------------------------
      _stateRcdataLessThanSign(cp) {
        if (cp === CODE_POINTS.SOLIDUS) {
          this.state = State.RCDATA_END_TAG_OPEN;
        } else {
          this._emitChars("<");
          this.state = State.RCDATA;
          this._stateRcdata(cp);
        }
      }
      // RCDATA end tag open state
      //------------------------------------------------------------------
      _stateRcdataEndTagOpen(cp) {
        if (isAsciiLetter(cp)) {
          this.state = State.RCDATA_END_TAG_NAME;
          this._stateRcdataEndTagName(cp);
        } else {
          this._emitChars("</");
          this.state = State.RCDATA;
          this._stateRcdata(cp);
        }
      }
      handleSpecialEndTag(_cp) {
        if (!this.preprocessor.startsWith(this.lastStartTagName, false)) {
          return !this._ensureHibernation();
        }
        this._createEndTagToken();
        const token = this.currentToken;
        token.tagName = this.lastStartTagName;
        const cp = this.preprocessor.peek(this.lastStartTagName.length);
        switch (cp) {
          case CODE_POINTS.SPACE:
          case CODE_POINTS.LINE_FEED:
          case CODE_POINTS.TABULATION:
          case CODE_POINTS.FORM_FEED: {
            this._advanceBy(this.lastStartTagName.length);
            this.state = State.BEFORE_ATTRIBUTE_NAME;
            return false;
          }
          case CODE_POINTS.SOLIDUS: {
            this._advanceBy(this.lastStartTagName.length);
            this.state = State.SELF_CLOSING_START_TAG;
            return false;
          }
          case CODE_POINTS.GREATER_THAN_SIGN: {
            this._advanceBy(this.lastStartTagName.length);
            this.emitCurrentTagToken();
            this.state = State.DATA;
            return false;
          }
          default: {
            return !this._ensureHibernation();
          }
        }
      }
      // RCDATA end tag name state
      //------------------------------------------------------------------
      _stateRcdataEndTagName(cp) {
        if (this.handleSpecialEndTag(cp)) {
          this._emitChars("</");
          this.state = State.RCDATA;
          this._stateRcdata(cp);
        }
      }
      // RAWTEXT less-than sign state
      //------------------------------------------------------------------
      _stateRawtextLessThanSign(cp) {
        if (cp === CODE_POINTS.SOLIDUS) {
          this.state = State.RAWTEXT_END_TAG_OPEN;
        } else {
          this._emitChars("<");
          this.state = State.RAWTEXT;
          this._stateRawtext(cp);
        }
      }
      // RAWTEXT end tag open state
      //------------------------------------------------------------------
      _stateRawtextEndTagOpen(cp) {
        if (isAsciiLetter(cp)) {
          this.state = State.RAWTEXT_END_TAG_NAME;
          this._stateRawtextEndTagName(cp);
        } else {
          this._emitChars("</");
          this.state = State.RAWTEXT;
          this._stateRawtext(cp);
        }
      }
      // RAWTEXT end tag name state
      //------------------------------------------------------------------
      _stateRawtextEndTagName(cp) {
        if (this.handleSpecialEndTag(cp)) {
          this._emitChars("</");
          this.state = State.RAWTEXT;
          this._stateRawtext(cp);
        }
      }
      // Script data less-than sign state
      //------------------------------------------------------------------
      _stateScriptDataLessThanSign(cp) {
        switch (cp) {
          case CODE_POINTS.SOLIDUS: {
            this.state = State.SCRIPT_DATA_END_TAG_OPEN;
            break;
          }
          case CODE_POINTS.EXCLAMATION_MARK: {
            this.state = State.SCRIPT_DATA_ESCAPE_START;
            this._emitChars("<!");
            break;
          }
          default: {
            this._emitChars("<");
            this.state = State.SCRIPT_DATA;
            this._stateScriptData(cp);
          }
        }
      }
      // Script data end tag open state
      //------------------------------------------------------------------
      _stateScriptDataEndTagOpen(cp) {
        if (isAsciiLetter(cp)) {
          this.state = State.SCRIPT_DATA_END_TAG_NAME;
          this._stateScriptDataEndTagName(cp);
        } else {
          this._emitChars("</");
          this.state = State.SCRIPT_DATA;
          this._stateScriptData(cp);
        }
      }
      // Script data end tag name state
      //------------------------------------------------------------------
      _stateScriptDataEndTagName(cp) {
        if (this.handleSpecialEndTag(cp)) {
          this._emitChars("</");
          this.state = State.SCRIPT_DATA;
          this._stateScriptData(cp);
        }
      }
      // Script data escape start state
      //------------------------------------------------------------------
      _stateScriptDataEscapeStart(cp) {
        if (cp === CODE_POINTS.HYPHEN_MINUS) {
          this.state = State.SCRIPT_DATA_ESCAPE_START_DASH;
          this._emitChars("-");
        } else {
          this.state = State.SCRIPT_DATA;
          this._stateScriptData(cp);
        }
      }
      // Script data escape start dash state
      //------------------------------------------------------------------
      _stateScriptDataEscapeStartDash(cp) {
        if (cp === CODE_POINTS.HYPHEN_MINUS) {
          this.state = State.SCRIPT_DATA_ESCAPED_DASH_DASH;
          this._emitChars("-");
        } else {
          this.state = State.SCRIPT_DATA;
          this._stateScriptData(cp);
        }
      }
      // Script data escaped state
      //------------------------------------------------------------------
      _stateScriptDataEscaped(cp) {
        switch (cp) {
          case CODE_POINTS.HYPHEN_MINUS: {
            this.state = State.SCRIPT_DATA_ESCAPED_DASH;
            this._emitChars("-");
            break;
          }
          case CODE_POINTS.LESS_THAN_SIGN: {
            this.state = State.SCRIPT_DATA_ESCAPED_LESS_THAN_SIGN;
            break;
          }
          case CODE_POINTS.NULL: {
            this._err(ERR.unexpectedNullCharacter);
            this._emitChars(REPLACEMENT_CHARACTER);
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInScriptHtmlCommentLikeText);
            this._emitEOFToken();
            break;
          }
          default: {
            this._emitCodePoint(cp);
          }
        }
      }
      // Script data escaped dash state
      //------------------------------------------------------------------
      _stateScriptDataEscapedDash(cp) {
        switch (cp) {
          case CODE_POINTS.HYPHEN_MINUS: {
            this.state = State.SCRIPT_DATA_ESCAPED_DASH_DASH;
            this._emitChars("-");
            break;
          }
          case CODE_POINTS.LESS_THAN_SIGN: {
            this.state = State.SCRIPT_DATA_ESCAPED_LESS_THAN_SIGN;
            break;
          }
          case CODE_POINTS.NULL: {
            this._err(ERR.unexpectedNullCharacter);
            this.state = State.SCRIPT_DATA_ESCAPED;
            this._emitChars(REPLACEMENT_CHARACTER);
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInScriptHtmlCommentLikeText);
            this._emitEOFToken();
            break;
          }
          default: {
            this.state = State.SCRIPT_DATA_ESCAPED;
            this._emitCodePoint(cp);
          }
        }
      }
      // Script data escaped dash dash state
      //------------------------------------------------------------------
      _stateScriptDataEscapedDashDash(cp) {
        switch (cp) {
          case CODE_POINTS.HYPHEN_MINUS: {
            this._emitChars("-");
            break;
          }
          case CODE_POINTS.LESS_THAN_SIGN: {
            this.state = State.SCRIPT_DATA_ESCAPED_LESS_THAN_SIGN;
            break;
          }
          case CODE_POINTS.GREATER_THAN_SIGN: {
            this.state = State.SCRIPT_DATA;
            this._emitChars(">");
            break;
          }
          case CODE_POINTS.NULL: {
            this._err(ERR.unexpectedNullCharacter);
            this.state = State.SCRIPT_DATA_ESCAPED;
            this._emitChars(REPLACEMENT_CHARACTER);
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInScriptHtmlCommentLikeText);
            this._emitEOFToken();
            break;
          }
          default: {
            this.state = State.SCRIPT_DATA_ESCAPED;
            this._emitCodePoint(cp);
          }
        }
      }
      // Script data escaped less-than sign state
      //------------------------------------------------------------------
      _stateScriptDataEscapedLessThanSign(cp) {
        if (cp === CODE_POINTS.SOLIDUS) {
          this.state = State.SCRIPT_DATA_ESCAPED_END_TAG_OPEN;
        } else if (isAsciiLetter(cp)) {
          this._emitChars("<");
          this.state = State.SCRIPT_DATA_DOUBLE_ESCAPE_START;
          this._stateScriptDataDoubleEscapeStart(cp);
        } else {
          this._emitChars("<");
          this.state = State.SCRIPT_DATA_ESCAPED;
          this._stateScriptDataEscaped(cp);
        }
      }
      // Script data escaped end tag open state
      //------------------------------------------------------------------
      _stateScriptDataEscapedEndTagOpen(cp) {
        if (isAsciiLetter(cp)) {
          this.state = State.SCRIPT_DATA_ESCAPED_END_TAG_NAME;
          this._stateScriptDataEscapedEndTagName(cp);
        } else {
          this._emitChars("</");
          this.state = State.SCRIPT_DATA_ESCAPED;
          this._stateScriptDataEscaped(cp);
        }
      }
      // Script data escaped end tag name state
      //------------------------------------------------------------------
      _stateScriptDataEscapedEndTagName(cp) {
        if (this.handleSpecialEndTag(cp)) {
          this._emitChars("</");
          this.state = State.SCRIPT_DATA_ESCAPED;
          this._stateScriptDataEscaped(cp);
        }
      }
      // Script data double escape start state
      //------------------------------------------------------------------
      _stateScriptDataDoubleEscapeStart(cp) {
        if (this.preprocessor.startsWith(SEQUENCES.SCRIPT, false) && isScriptDataDoubleEscapeSequenceEnd(this.preprocessor.peek(SEQUENCES.SCRIPT.length))) {
          this._emitCodePoint(cp);
          for (let i = 0; i < SEQUENCES.SCRIPT.length; i++) {
            this._emitCodePoint(this._consume());
          }
          this.state = State.SCRIPT_DATA_DOUBLE_ESCAPED;
        } else if (!this._ensureHibernation()) {
          this.state = State.SCRIPT_DATA_ESCAPED;
          this._stateScriptDataEscaped(cp);
        }
      }
      // Script data double escaped state
      //------------------------------------------------------------------
      _stateScriptDataDoubleEscaped(cp) {
        switch (cp) {
          case CODE_POINTS.HYPHEN_MINUS: {
            this.state = State.SCRIPT_DATA_DOUBLE_ESCAPED_DASH;
            this._emitChars("-");
            break;
          }
          case CODE_POINTS.LESS_THAN_SIGN: {
            this.state = State.SCRIPT_DATA_DOUBLE_ESCAPED_LESS_THAN_SIGN;
            this._emitChars("<");
            break;
          }
          case CODE_POINTS.NULL: {
            this._err(ERR.unexpectedNullCharacter);
            this._emitChars(REPLACEMENT_CHARACTER);
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInScriptHtmlCommentLikeText);
            this._emitEOFToken();
            break;
          }
          default: {
            this._emitCodePoint(cp);
          }
        }
      }
      // Script data double escaped dash state
      //------------------------------------------------------------------
      _stateScriptDataDoubleEscapedDash(cp) {
        switch (cp) {
          case CODE_POINTS.HYPHEN_MINUS: {
            this.state = State.SCRIPT_DATA_DOUBLE_ESCAPED_DASH_DASH;
            this._emitChars("-");
            break;
          }
          case CODE_POINTS.LESS_THAN_SIGN: {
            this.state = State.SCRIPT_DATA_DOUBLE_ESCAPED_LESS_THAN_SIGN;
            this._emitChars("<");
            break;
          }
          case CODE_POINTS.NULL: {
            this._err(ERR.unexpectedNullCharacter);
            this.state = State.SCRIPT_DATA_DOUBLE_ESCAPED;
            this._emitChars(REPLACEMENT_CHARACTER);
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInScriptHtmlCommentLikeText);
            this._emitEOFToken();
            break;
          }
          default: {
            this.state = State.SCRIPT_DATA_DOUBLE_ESCAPED;
            this._emitCodePoint(cp);
          }
        }
      }
      // Script data double escaped dash dash state
      //------------------------------------------------------------------
      _stateScriptDataDoubleEscapedDashDash(cp) {
        switch (cp) {
          case CODE_POINTS.HYPHEN_MINUS: {
            this._emitChars("-");
            break;
          }
          case CODE_POINTS.LESS_THAN_SIGN: {
            this.state = State.SCRIPT_DATA_DOUBLE_ESCAPED_LESS_THAN_SIGN;
            this._emitChars("<");
            break;
          }
          case CODE_POINTS.GREATER_THAN_SIGN: {
            this.state = State.SCRIPT_DATA;
            this._emitChars(">");
            break;
          }
          case CODE_POINTS.NULL: {
            this._err(ERR.unexpectedNullCharacter);
            this.state = State.SCRIPT_DATA_DOUBLE_ESCAPED;
            this._emitChars(REPLACEMENT_CHARACTER);
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInScriptHtmlCommentLikeText);
            this._emitEOFToken();
            break;
          }
          default: {
            this.state = State.SCRIPT_DATA_DOUBLE_ESCAPED;
            this._emitCodePoint(cp);
          }
        }
      }
      // Script data double escaped less-than sign state
      //------------------------------------------------------------------
      _stateScriptDataDoubleEscapedLessThanSign(cp) {
        if (cp === CODE_POINTS.SOLIDUS) {
          this.state = State.SCRIPT_DATA_DOUBLE_ESCAPE_END;
          this._emitChars("/");
        } else {
          this.state = State.SCRIPT_DATA_DOUBLE_ESCAPED;
          this._stateScriptDataDoubleEscaped(cp);
        }
      }
      // Script data double escape end state
      //------------------------------------------------------------------
      _stateScriptDataDoubleEscapeEnd(cp) {
        if (this.preprocessor.startsWith(SEQUENCES.SCRIPT, false) && isScriptDataDoubleEscapeSequenceEnd(this.preprocessor.peek(SEQUENCES.SCRIPT.length))) {
          this._emitCodePoint(cp);
          for (let i = 0; i < SEQUENCES.SCRIPT.length; i++) {
            this._emitCodePoint(this._consume());
          }
          this.state = State.SCRIPT_DATA_ESCAPED;
        } else if (!this._ensureHibernation()) {
          this.state = State.SCRIPT_DATA_DOUBLE_ESCAPED;
          this._stateScriptDataDoubleEscaped(cp);
        }
      }
      // Before attribute name state
      //------------------------------------------------------------------
      _stateBeforeAttributeName(cp) {
        switch (cp) {
          case CODE_POINTS.SPACE:
          case CODE_POINTS.LINE_FEED:
          case CODE_POINTS.TABULATION:
          case CODE_POINTS.FORM_FEED: {
            break;
          }
          case CODE_POINTS.SOLIDUS:
          case CODE_POINTS.GREATER_THAN_SIGN:
          case CODE_POINTS.EOF: {
            this.state = State.AFTER_ATTRIBUTE_NAME;
            this._stateAfterAttributeName(cp);
            break;
          }
          case CODE_POINTS.EQUALS_SIGN: {
            this._err(ERR.unexpectedEqualsSignBeforeAttributeName);
            this._createAttr("=");
            this.state = State.ATTRIBUTE_NAME;
            break;
          }
          default: {
            this._createAttr("");
            this.state = State.ATTRIBUTE_NAME;
            this._stateAttributeName(cp);
          }
        }
      }
      // Attribute name state
      //------------------------------------------------------------------
      _stateAttributeName(cp) {
        switch (cp) {
          case CODE_POINTS.SPACE:
          case CODE_POINTS.LINE_FEED:
          case CODE_POINTS.TABULATION:
          case CODE_POINTS.FORM_FEED:
          case CODE_POINTS.SOLIDUS:
          case CODE_POINTS.GREATER_THAN_SIGN:
          case CODE_POINTS.EOF: {
            this._leaveAttrName();
            this.state = State.AFTER_ATTRIBUTE_NAME;
            this._stateAfterAttributeName(cp);
            break;
          }
          case CODE_POINTS.EQUALS_SIGN: {
            this._leaveAttrName();
            this.state = State.BEFORE_ATTRIBUTE_VALUE;
            break;
          }
          case CODE_POINTS.QUOTATION_MARK:
          case CODE_POINTS.APOSTROPHE:
          case CODE_POINTS.LESS_THAN_SIGN: {
            this._err(ERR.unexpectedCharacterInAttributeName);
            this.currentAttr.name += String.fromCodePoint(cp);
            break;
          }
          case CODE_POINTS.NULL: {
            this._err(ERR.unexpectedNullCharacter);
            this.currentAttr.name += REPLACEMENT_CHARACTER;
            break;
          }
          default: {
            this.currentAttr.name += String.fromCodePoint(isAsciiUpper(cp) ? toAsciiLower(cp) : cp);
          }
        }
      }
      // After attribute name state
      //------------------------------------------------------------------
      _stateAfterAttributeName(cp) {
        switch (cp) {
          case CODE_POINTS.SPACE:
          case CODE_POINTS.LINE_FEED:
          case CODE_POINTS.TABULATION:
          case CODE_POINTS.FORM_FEED: {
            break;
          }
          case CODE_POINTS.SOLIDUS: {
            this.state = State.SELF_CLOSING_START_TAG;
            break;
          }
          case CODE_POINTS.EQUALS_SIGN: {
            this.state = State.BEFORE_ATTRIBUTE_VALUE;
            break;
          }
          case CODE_POINTS.GREATER_THAN_SIGN: {
            this.state = State.DATA;
            this.emitCurrentTagToken();
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInTag);
            this._emitEOFToken();
            break;
          }
          default: {
            this._createAttr("");
            this.state = State.ATTRIBUTE_NAME;
            this._stateAttributeName(cp);
          }
        }
      }
      // Before attribute value state
      //------------------------------------------------------------------
      _stateBeforeAttributeValue(cp) {
        switch (cp) {
          case CODE_POINTS.SPACE:
          case CODE_POINTS.LINE_FEED:
          case CODE_POINTS.TABULATION:
          case CODE_POINTS.FORM_FEED: {
            break;
          }
          case CODE_POINTS.QUOTATION_MARK: {
            this.state = State.ATTRIBUTE_VALUE_DOUBLE_QUOTED;
            break;
          }
          case CODE_POINTS.APOSTROPHE: {
            this.state = State.ATTRIBUTE_VALUE_SINGLE_QUOTED;
            break;
          }
          case CODE_POINTS.GREATER_THAN_SIGN: {
            this._err(ERR.missingAttributeValue);
            this.state = State.DATA;
            this.emitCurrentTagToken();
            break;
          }
          default: {
            this.state = State.ATTRIBUTE_VALUE_UNQUOTED;
            this._stateAttributeValueUnquoted(cp);
          }
        }
      }
      // Attribute value (double-quoted) state
      //------------------------------------------------------------------
      _stateAttributeValueDoubleQuoted(cp) {
        switch (cp) {
          case CODE_POINTS.QUOTATION_MARK: {
            this.state = State.AFTER_ATTRIBUTE_VALUE_QUOTED;
            break;
          }
          case CODE_POINTS.AMPERSAND: {
            this._startCharacterReference();
            break;
          }
          case CODE_POINTS.NULL: {
            this._err(ERR.unexpectedNullCharacter);
            this.currentAttr.value += REPLACEMENT_CHARACTER;
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInTag);
            this._emitEOFToken();
            break;
          }
          default: {
            this.currentAttr.value += String.fromCodePoint(cp);
          }
        }
      }
      // Attribute value (single-quoted) state
      //------------------------------------------------------------------
      _stateAttributeValueSingleQuoted(cp) {
        switch (cp) {
          case CODE_POINTS.APOSTROPHE: {
            this.state = State.AFTER_ATTRIBUTE_VALUE_QUOTED;
            break;
          }
          case CODE_POINTS.AMPERSAND: {
            this._startCharacterReference();
            break;
          }
          case CODE_POINTS.NULL: {
            this._err(ERR.unexpectedNullCharacter);
            this.currentAttr.value += REPLACEMENT_CHARACTER;
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInTag);
            this._emitEOFToken();
            break;
          }
          default: {
            this.currentAttr.value += String.fromCodePoint(cp);
          }
        }
      }
      // Attribute value (unquoted) state
      //------------------------------------------------------------------
      _stateAttributeValueUnquoted(cp) {
        switch (cp) {
          case CODE_POINTS.SPACE:
          case CODE_POINTS.LINE_FEED:
          case CODE_POINTS.TABULATION:
          case CODE_POINTS.FORM_FEED: {
            this._leaveAttrValue();
            this.state = State.BEFORE_ATTRIBUTE_NAME;
            break;
          }
          case CODE_POINTS.AMPERSAND: {
            this._startCharacterReference();
            break;
          }
          case CODE_POINTS.GREATER_THAN_SIGN: {
            this._leaveAttrValue();
            this.state = State.DATA;
            this.emitCurrentTagToken();
            break;
          }
          case CODE_POINTS.NULL: {
            this._err(ERR.unexpectedNullCharacter);
            this.currentAttr.value += REPLACEMENT_CHARACTER;
            break;
          }
          case CODE_POINTS.QUOTATION_MARK:
          case CODE_POINTS.APOSTROPHE:
          case CODE_POINTS.LESS_THAN_SIGN:
          case CODE_POINTS.EQUALS_SIGN:
          case CODE_POINTS.GRAVE_ACCENT: {
            this._err(ERR.unexpectedCharacterInUnquotedAttributeValue);
            this.currentAttr.value += String.fromCodePoint(cp);
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInTag);
            this._emitEOFToken();
            break;
          }
          default: {
            this.currentAttr.value += String.fromCodePoint(cp);
          }
        }
      }
      // After attribute value (quoted) state
      //------------------------------------------------------------------
      _stateAfterAttributeValueQuoted(cp) {
        switch (cp) {
          case CODE_POINTS.SPACE:
          case CODE_POINTS.LINE_FEED:
          case CODE_POINTS.TABULATION:
          case CODE_POINTS.FORM_FEED: {
            this._leaveAttrValue();
            this.state = State.BEFORE_ATTRIBUTE_NAME;
            break;
          }
          case CODE_POINTS.SOLIDUS: {
            this._leaveAttrValue();
            this.state = State.SELF_CLOSING_START_TAG;
            break;
          }
          case CODE_POINTS.GREATER_THAN_SIGN: {
            this._leaveAttrValue();
            this.state = State.DATA;
            this.emitCurrentTagToken();
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInTag);
            this._emitEOFToken();
            break;
          }
          default: {
            this._err(ERR.missingWhitespaceBetweenAttributes);
            this.state = State.BEFORE_ATTRIBUTE_NAME;
            this._stateBeforeAttributeName(cp);
          }
        }
      }
      // Self-closing start tag state
      //------------------------------------------------------------------
      _stateSelfClosingStartTag(cp) {
        switch (cp) {
          case CODE_POINTS.GREATER_THAN_SIGN: {
            const token = this.currentToken;
            token.selfClosing = true;
            this.state = State.DATA;
            this.emitCurrentTagToken();
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInTag);
            this._emitEOFToken();
            break;
          }
          default: {
            this._err(ERR.unexpectedSolidusInTag);
            this.state = State.BEFORE_ATTRIBUTE_NAME;
            this._stateBeforeAttributeName(cp);
          }
        }
      }
      // Bogus comment state
      //------------------------------------------------------------------
      _stateBogusComment(cp) {
        const token = this.currentToken;
        switch (cp) {
          case CODE_POINTS.GREATER_THAN_SIGN: {
            this.state = State.DATA;
            this.emitCurrentComment(token);
            break;
          }
          case CODE_POINTS.EOF: {
            this.emitCurrentComment(token);
            this._emitEOFToken();
            break;
          }
          case CODE_POINTS.NULL: {
            this._err(ERR.unexpectedNullCharacter);
            token.data += REPLACEMENT_CHARACTER;
            break;
          }
          default: {
            token.data += String.fromCodePoint(cp);
          }
        }
      }
      // Markup declaration open state
      //------------------------------------------------------------------
      _stateMarkupDeclarationOpen(cp) {
        if (this._consumeSequenceIfMatch(SEQUENCES.DASH_DASH, true)) {
          this._createCommentToken(SEQUENCES.DASH_DASH.length + 1);
          this.state = State.COMMENT_START;
        } else if (this._consumeSequenceIfMatch(SEQUENCES.DOCTYPE, false)) {
          this.currentLocation = this.getCurrentLocation(SEQUENCES.DOCTYPE.length + 1);
          this.state = State.DOCTYPE;
        } else if (this._consumeSequenceIfMatch(SEQUENCES.CDATA_START, true)) {
          if (this.inForeignNode) {
            this.state = State.CDATA_SECTION;
          } else {
            this._err(ERR.cdataInHtmlContent);
            this._createCommentToken(SEQUENCES.CDATA_START.length + 1);
            this.currentToken.data = "[CDATA[";
            this.state = State.BOGUS_COMMENT;
          }
        } else if (!this._ensureHibernation()) {
          this._err(ERR.incorrectlyOpenedComment);
          this._createCommentToken(2);
          this.state = State.BOGUS_COMMENT;
          this._stateBogusComment(cp);
        }
      }
      // Comment start state
      //------------------------------------------------------------------
      _stateCommentStart(cp) {
        switch (cp) {
          case CODE_POINTS.HYPHEN_MINUS: {
            this.state = State.COMMENT_START_DASH;
            break;
          }
          case CODE_POINTS.GREATER_THAN_SIGN: {
            this._err(ERR.abruptClosingOfEmptyComment);
            this.state = State.DATA;
            const token = this.currentToken;
            this.emitCurrentComment(token);
            break;
          }
          default: {
            this.state = State.COMMENT;
            this._stateComment(cp);
          }
        }
      }
      // Comment start dash state
      //------------------------------------------------------------------
      _stateCommentStartDash(cp) {
        const token = this.currentToken;
        switch (cp) {
          case CODE_POINTS.HYPHEN_MINUS: {
            this.state = State.COMMENT_END;
            break;
          }
          case CODE_POINTS.GREATER_THAN_SIGN: {
            this._err(ERR.abruptClosingOfEmptyComment);
            this.state = State.DATA;
            this.emitCurrentComment(token);
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInComment);
            this.emitCurrentComment(token);
            this._emitEOFToken();
            break;
          }
          default: {
            token.data += "-";
            this.state = State.COMMENT;
            this._stateComment(cp);
          }
        }
      }
      // Comment state
      //------------------------------------------------------------------
      _stateComment(cp) {
        const token = this.currentToken;
        switch (cp) {
          case CODE_POINTS.HYPHEN_MINUS: {
            this.state = State.COMMENT_END_DASH;
            break;
          }
          case CODE_POINTS.LESS_THAN_SIGN: {
            token.data += "<";
            this.state = State.COMMENT_LESS_THAN_SIGN;
            break;
          }
          case CODE_POINTS.NULL: {
            this._err(ERR.unexpectedNullCharacter);
            token.data += REPLACEMENT_CHARACTER;
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInComment);
            this.emitCurrentComment(token);
            this._emitEOFToken();
            break;
          }
          default: {
            token.data += String.fromCodePoint(cp);
          }
        }
      }
      // Comment less-than sign state
      //------------------------------------------------------------------
      _stateCommentLessThanSign(cp) {
        const token = this.currentToken;
        switch (cp) {
          case CODE_POINTS.EXCLAMATION_MARK: {
            token.data += "!";
            this.state = State.COMMENT_LESS_THAN_SIGN_BANG;
            break;
          }
          case CODE_POINTS.LESS_THAN_SIGN: {
            token.data += "<";
            break;
          }
          default: {
            this.state = State.COMMENT;
            this._stateComment(cp);
          }
        }
      }
      // Comment less-than sign bang state
      //------------------------------------------------------------------
      _stateCommentLessThanSignBang(cp) {
        if (cp === CODE_POINTS.HYPHEN_MINUS) {
          this.state = State.COMMENT_LESS_THAN_SIGN_BANG_DASH;
        } else {
          this.state = State.COMMENT;
          this._stateComment(cp);
        }
      }
      // Comment less-than sign bang dash state
      //------------------------------------------------------------------
      _stateCommentLessThanSignBangDash(cp) {
        if (cp === CODE_POINTS.HYPHEN_MINUS) {
          this.state = State.COMMENT_LESS_THAN_SIGN_BANG_DASH_DASH;
        } else {
          this.state = State.COMMENT_END_DASH;
          this._stateCommentEndDash(cp);
        }
      }
      // Comment less-than sign bang dash dash state
      //------------------------------------------------------------------
      _stateCommentLessThanSignBangDashDash(cp) {
        if (cp !== CODE_POINTS.GREATER_THAN_SIGN && cp !== CODE_POINTS.EOF) {
          this._err(ERR.nestedComment);
        }
        this.state = State.COMMENT_END;
        this._stateCommentEnd(cp);
      }
      // Comment end dash state
      //------------------------------------------------------------------
      _stateCommentEndDash(cp) {
        const token = this.currentToken;
        switch (cp) {
          case CODE_POINTS.HYPHEN_MINUS: {
            this.state = State.COMMENT_END;
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInComment);
            this.emitCurrentComment(token);
            this._emitEOFToken();
            break;
          }
          default: {
            token.data += "-";
            this.state = State.COMMENT;
            this._stateComment(cp);
          }
        }
      }
      // Comment end state
      //------------------------------------------------------------------
      _stateCommentEnd(cp) {
        const token = this.currentToken;
        switch (cp) {
          case CODE_POINTS.GREATER_THAN_SIGN: {
            this.state = State.DATA;
            this.emitCurrentComment(token);
            break;
          }
          case CODE_POINTS.EXCLAMATION_MARK: {
            this.state = State.COMMENT_END_BANG;
            break;
          }
          case CODE_POINTS.HYPHEN_MINUS: {
            token.data += "-";
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInComment);
            this.emitCurrentComment(token);
            this._emitEOFToken();
            break;
          }
          default: {
            token.data += "--";
            this.state = State.COMMENT;
            this._stateComment(cp);
          }
        }
      }
      // Comment end bang state
      //------------------------------------------------------------------
      _stateCommentEndBang(cp) {
        const token = this.currentToken;
        switch (cp) {
          case CODE_POINTS.HYPHEN_MINUS: {
            token.data += "--!";
            this.state = State.COMMENT_END_DASH;
            break;
          }
          case CODE_POINTS.GREATER_THAN_SIGN: {
            this._err(ERR.incorrectlyClosedComment);
            this.state = State.DATA;
            this.emitCurrentComment(token);
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInComment);
            this.emitCurrentComment(token);
            this._emitEOFToken();
            break;
          }
          default: {
            token.data += "--!";
            this.state = State.COMMENT;
            this._stateComment(cp);
          }
        }
      }
      // DOCTYPE state
      //------------------------------------------------------------------
      _stateDoctype(cp) {
        switch (cp) {
          case CODE_POINTS.SPACE:
          case CODE_POINTS.LINE_FEED:
          case CODE_POINTS.TABULATION:
          case CODE_POINTS.FORM_FEED: {
            this.state = State.BEFORE_DOCTYPE_NAME;
            break;
          }
          case CODE_POINTS.GREATER_THAN_SIGN: {
            this.state = State.BEFORE_DOCTYPE_NAME;
            this._stateBeforeDoctypeName(cp);
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInDoctype);
            this._createDoctypeToken(null);
            const token = this.currentToken;
            token.forceQuirks = true;
            this.emitCurrentDoctype(token);
            this._emitEOFToken();
            break;
          }
          default: {
            this._err(ERR.missingWhitespaceBeforeDoctypeName);
            this.state = State.BEFORE_DOCTYPE_NAME;
            this._stateBeforeDoctypeName(cp);
          }
        }
      }
      // Before DOCTYPE name state
      //------------------------------------------------------------------
      _stateBeforeDoctypeName(cp) {
        if (isAsciiUpper(cp)) {
          this._createDoctypeToken(String.fromCharCode(toAsciiLower(cp)));
          this.state = State.DOCTYPE_NAME;
        } else
          switch (cp) {
            case CODE_POINTS.SPACE:
            case CODE_POINTS.LINE_FEED:
            case CODE_POINTS.TABULATION:
            case CODE_POINTS.FORM_FEED: {
              break;
            }
            case CODE_POINTS.NULL: {
              this._err(ERR.unexpectedNullCharacter);
              this._createDoctypeToken(REPLACEMENT_CHARACTER);
              this.state = State.DOCTYPE_NAME;
              break;
            }
            case CODE_POINTS.GREATER_THAN_SIGN: {
              this._err(ERR.missingDoctypeName);
              this._createDoctypeToken(null);
              const token = this.currentToken;
              token.forceQuirks = true;
              this.emitCurrentDoctype(token);
              this.state = State.DATA;
              break;
            }
            case CODE_POINTS.EOF: {
              this._err(ERR.eofInDoctype);
              this._createDoctypeToken(null);
              const token = this.currentToken;
              token.forceQuirks = true;
              this.emitCurrentDoctype(token);
              this._emitEOFToken();
              break;
            }
            default: {
              this._createDoctypeToken(String.fromCodePoint(cp));
              this.state = State.DOCTYPE_NAME;
            }
          }
      }
      // DOCTYPE name state
      //------------------------------------------------------------------
      _stateDoctypeName(cp) {
        const token = this.currentToken;
        switch (cp) {
          case CODE_POINTS.SPACE:
          case CODE_POINTS.LINE_FEED:
          case CODE_POINTS.TABULATION:
          case CODE_POINTS.FORM_FEED: {
            this.state = State.AFTER_DOCTYPE_NAME;
            break;
          }
          case CODE_POINTS.GREATER_THAN_SIGN: {
            this.state = State.DATA;
            this.emitCurrentDoctype(token);
            break;
          }
          case CODE_POINTS.NULL: {
            this._err(ERR.unexpectedNullCharacter);
            token.name += REPLACEMENT_CHARACTER;
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInDoctype);
            token.forceQuirks = true;
            this.emitCurrentDoctype(token);
            this._emitEOFToken();
            break;
          }
          default: {
            token.name += String.fromCodePoint(isAsciiUpper(cp) ? toAsciiLower(cp) : cp);
          }
        }
      }
      // After DOCTYPE name state
      //------------------------------------------------------------------
      _stateAfterDoctypeName(cp) {
        const token = this.currentToken;
        switch (cp) {
          case CODE_POINTS.SPACE:
          case CODE_POINTS.LINE_FEED:
          case CODE_POINTS.TABULATION:
          case CODE_POINTS.FORM_FEED: {
            break;
          }
          case CODE_POINTS.GREATER_THAN_SIGN: {
            this.state = State.DATA;
            this.emitCurrentDoctype(token);
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInDoctype);
            token.forceQuirks = true;
            this.emitCurrentDoctype(token);
            this._emitEOFToken();
            break;
          }
          default: {
            if (this._consumeSequenceIfMatch(SEQUENCES.PUBLIC, false)) {
              this.state = State.AFTER_DOCTYPE_PUBLIC_KEYWORD;
            } else if (this._consumeSequenceIfMatch(SEQUENCES.SYSTEM, false)) {
              this.state = State.AFTER_DOCTYPE_SYSTEM_KEYWORD;
            } else if (!this._ensureHibernation()) {
              this._err(ERR.invalidCharacterSequenceAfterDoctypeName);
              token.forceQuirks = true;
              this.state = State.BOGUS_DOCTYPE;
              this._stateBogusDoctype(cp);
            }
          }
        }
      }
      // After DOCTYPE public keyword state
      //------------------------------------------------------------------
      _stateAfterDoctypePublicKeyword(cp) {
        const token = this.currentToken;
        switch (cp) {
          case CODE_POINTS.SPACE:
          case CODE_POINTS.LINE_FEED:
          case CODE_POINTS.TABULATION:
          case CODE_POINTS.FORM_FEED: {
            this.state = State.BEFORE_DOCTYPE_PUBLIC_IDENTIFIER;
            break;
          }
          case CODE_POINTS.QUOTATION_MARK: {
            this._err(ERR.missingWhitespaceAfterDoctypePublicKeyword);
            token.publicId = "";
            this.state = State.DOCTYPE_PUBLIC_IDENTIFIER_DOUBLE_QUOTED;
            break;
          }
          case CODE_POINTS.APOSTROPHE: {
            this._err(ERR.missingWhitespaceAfterDoctypePublicKeyword);
            token.publicId = "";
            this.state = State.DOCTYPE_PUBLIC_IDENTIFIER_SINGLE_QUOTED;
            break;
          }
          case CODE_POINTS.GREATER_THAN_SIGN: {
            this._err(ERR.missingDoctypePublicIdentifier);
            token.forceQuirks = true;
            this.state = State.DATA;
            this.emitCurrentDoctype(token);
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInDoctype);
            token.forceQuirks = true;
            this.emitCurrentDoctype(token);
            this._emitEOFToken();
            break;
          }
          default: {
            this._err(ERR.missingQuoteBeforeDoctypePublicIdentifier);
            token.forceQuirks = true;
            this.state = State.BOGUS_DOCTYPE;
            this._stateBogusDoctype(cp);
          }
        }
      }
      // Before DOCTYPE public identifier state
      //------------------------------------------------------------------
      _stateBeforeDoctypePublicIdentifier(cp) {
        const token = this.currentToken;
        switch (cp) {
          case CODE_POINTS.SPACE:
          case CODE_POINTS.LINE_FEED:
          case CODE_POINTS.TABULATION:
          case CODE_POINTS.FORM_FEED: {
            break;
          }
          case CODE_POINTS.QUOTATION_MARK: {
            token.publicId = "";
            this.state = State.DOCTYPE_PUBLIC_IDENTIFIER_DOUBLE_QUOTED;
            break;
          }
          case CODE_POINTS.APOSTROPHE: {
            token.publicId = "";
            this.state = State.DOCTYPE_PUBLIC_IDENTIFIER_SINGLE_QUOTED;
            break;
          }
          case CODE_POINTS.GREATER_THAN_SIGN: {
            this._err(ERR.missingDoctypePublicIdentifier);
            token.forceQuirks = true;
            this.state = State.DATA;
            this.emitCurrentDoctype(token);
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInDoctype);
            token.forceQuirks = true;
            this.emitCurrentDoctype(token);
            this._emitEOFToken();
            break;
          }
          default: {
            this._err(ERR.missingQuoteBeforeDoctypePublicIdentifier);
            token.forceQuirks = true;
            this.state = State.BOGUS_DOCTYPE;
            this._stateBogusDoctype(cp);
          }
        }
      }
      // DOCTYPE public identifier (double-quoted) state
      //------------------------------------------------------------------
      _stateDoctypePublicIdentifierDoubleQuoted(cp) {
        const token = this.currentToken;
        switch (cp) {
          case CODE_POINTS.QUOTATION_MARK: {
            this.state = State.AFTER_DOCTYPE_PUBLIC_IDENTIFIER;
            break;
          }
          case CODE_POINTS.NULL: {
            this._err(ERR.unexpectedNullCharacter);
            token.publicId += REPLACEMENT_CHARACTER;
            break;
          }
          case CODE_POINTS.GREATER_THAN_SIGN: {
            this._err(ERR.abruptDoctypePublicIdentifier);
            token.forceQuirks = true;
            this.emitCurrentDoctype(token);
            this.state = State.DATA;
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInDoctype);
            token.forceQuirks = true;
            this.emitCurrentDoctype(token);
            this._emitEOFToken();
            break;
          }
          default: {
            token.publicId += String.fromCodePoint(cp);
          }
        }
      }
      // DOCTYPE public identifier (single-quoted) state
      //------------------------------------------------------------------
      _stateDoctypePublicIdentifierSingleQuoted(cp) {
        const token = this.currentToken;
        switch (cp) {
          case CODE_POINTS.APOSTROPHE: {
            this.state = State.AFTER_DOCTYPE_PUBLIC_IDENTIFIER;
            break;
          }
          case CODE_POINTS.NULL: {
            this._err(ERR.unexpectedNullCharacter);
            token.publicId += REPLACEMENT_CHARACTER;
            break;
          }
          case CODE_POINTS.GREATER_THAN_SIGN: {
            this._err(ERR.abruptDoctypePublicIdentifier);
            token.forceQuirks = true;
            this.emitCurrentDoctype(token);
            this.state = State.DATA;
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInDoctype);
            token.forceQuirks = true;
            this.emitCurrentDoctype(token);
            this._emitEOFToken();
            break;
          }
          default: {
            token.publicId += String.fromCodePoint(cp);
          }
        }
      }
      // After DOCTYPE public identifier state
      //------------------------------------------------------------------
      _stateAfterDoctypePublicIdentifier(cp) {
        const token = this.currentToken;
        switch (cp) {
          case CODE_POINTS.SPACE:
          case CODE_POINTS.LINE_FEED:
          case CODE_POINTS.TABULATION:
          case CODE_POINTS.FORM_FEED: {
            this.state = State.BETWEEN_DOCTYPE_PUBLIC_AND_SYSTEM_IDENTIFIERS;
            break;
          }
          case CODE_POINTS.GREATER_THAN_SIGN: {
            this.state = State.DATA;
            this.emitCurrentDoctype(token);
            break;
          }
          case CODE_POINTS.QUOTATION_MARK: {
            this._err(ERR.missingWhitespaceBetweenDoctypePublicAndSystemIdentifiers);
            token.systemId = "";
            this.state = State.DOCTYPE_SYSTEM_IDENTIFIER_DOUBLE_QUOTED;
            break;
          }
          case CODE_POINTS.APOSTROPHE: {
            this._err(ERR.missingWhitespaceBetweenDoctypePublicAndSystemIdentifiers);
            token.systemId = "";
            this.state = State.DOCTYPE_SYSTEM_IDENTIFIER_SINGLE_QUOTED;
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInDoctype);
            token.forceQuirks = true;
            this.emitCurrentDoctype(token);
            this._emitEOFToken();
            break;
          }
          default: {
            this._err(ERR.missingQuoteBeforeDoctypeSystemIdentifier);
            token.forceQuirks = true;
            this.state = State.BOGUS_DOCTYPE;
            this._stateBogusDoctype(cp);
          }
        }
      }
      // Between DOCTYPE public and system identifiers state
      //------------------------------------------------------------------
      _stateBetweenDoctypePublicAndSystemIdentifiers(cp) {
        const token = this.currentToken;
        switch (cp) {
          case CODE_POINTS.SPACE:
          case CODE_POINTS.LINE_FEED:
          case CODE_POINTS.TABULATION:
          case CODE_POINTS.FORM_FEED: {
            break;
          }
          case CODE_POINTS.GREATER_THAN_SIGN: {
            this.emitCurrentDoctype(token);
            this.state = State.DATA;
            break;
          }
          case CODE_POINTS.QUOTATION_MARK: {
            token.systemId = "";
            this.state = State.DOCTYPE_SYSTEM_IDENTIFIER_DOUBLE_QUOTED;
            break;
          }
          case CODE_POINTS.APOSTROPHE: {
            token.systemId = "";
            this.state = State.DOCTYPE_SYSTEM_IDENTIFIER_SINGLE_QUOTED;
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInDoctype);
            token.forceQuirks = true;
            this.emitCurrentDoctype(token);
            this._emitEOFToken();
            break;
          }
          default: {
            this._err(ERR.missingQuoteBeforeDoctypeSystemIdentifier);
            token.forceQuirks = true;
            this.state = State.BOGUS_DOCTYPE;
            this._stateBogusDoctype(cp);
          }
        }
      }
      // After DOCTYPE system keyword state
      //------------------------------------------------------------------
      _stateAfterDoctypeSystemKeyword(cp) {
        const token = this.currentToken;
        switch (cp) {
          case CODE_POINTS.SPACE:
          case CODE_POINTS.LINE_FEED:
          case CODE_POINTS.TABULATION:
          case CODE_POINTS.FORM_FEED: {
            this.state = State.BEFORE_DOCTYPE_SYSTEM_IDENTIFIER;
            break;
          }
          case CODE_POINTS.QUOTATION_MARK: {
            this._err(ERR.missingWhitespaceAfterDoctypeSystemKeyword);
            token.systemId = "";
            this.state = State.DOCTYPE_SYSTEM_IDENTIFIER_DOUBLE_QUOTED;
            break;
          }
          case CODE_POINTS.APOSTROPHE: {
            this._err(ERR.missingWhitespaceAfterDoctypeSystemKeyword);
            token.systemId = "";
            this.state = State.DOCTYPE_SYSTEM_IDENTIFIER_SINGLE_QUOTED;
            break;
          }
          case CODE_POINTS.GREATER_THAN_SIGN: {
            this._err(ERR.missingDoctypeSystemIdentifier);
            token.forceQuirks = true;
            this.state = State.DATA;
            this.emitCurrentDoctype(token);
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInDoctype);
            token.forceQuirks = true;
            this.emitCurrentDoctype(token);
            this._emitEOFToken();
            break;
          }
          default: {
            this._err(ERR.missingQuoteBeforeDoctypeSystemIdentifier);
            token.forceQuirks = true;
            this.state = State.BOGUS_DOCTYPE;
            this._stateBogusDoctype(cp);
          }
        }
      }
      // Before DOCTYPE system identifier state
      //------------------------------------------------------------------
      _stateBeforeDoctypeSystemIdentifier(cp) {
        const token = this.currentToken;
        switch (cp) {
          case CODE_POINTS.SPACE:
          case CODE_POINTS.LINE_FEED:
          case CODE_POINTS.TABULATION:
          case CODE_POINTS.FORM_FEED: {
            break;
          }
          case CODE_POINTS.QUOTATION_MARK: {
            token.systemId = "";
            this.state = State.DOCTYPE_SYSTEM_IDENTIFIER_DOUBLE_QUOTED;
            break;
          }
          case CODE_POINTS.APOSTROPHE: {
            token.systemId = "";
            this.state = State.DOCTYPE_SYSTEM_IDENTIFIER_SINGLE_QUOTED;
            break;
          }
          case CODE_POINTS.GREATER_THAN_SIGN: {
            this._err(ERR.missingDoctypeSystemIdentifier);
            token.forceQuirks = true;
            this.state = State.DATA;
            this.emitCurrentDoctype(token);
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInDoctype);
            token.forceQuirks = true;
            this.emitCurrentDoctype(token);
            this._emitEOFToken();
            break;
          }
          default: {
            this._err(ERR.missingQuoteBeforeDoctypeSystemIdentifier);
            token.forceQuirks = true;
            this.state = State.BOGUS_DOCTYPE;
            this._stateBogusDoctype(cp);
          }
        }
      }
      // DOCTYPE system identifier (double-quoted) state
      //------------------------------------------------------------------
      _stateDoctypeSystemIdentifierDoubleQuoted(cp) {
        const token = this.currentToken;
        switch (cp) {
          case CODE_POINTS.QUOTATION_MARK: {
            this.state = State.AFTER_DOCTYPE_SYSTEM_IDENTIFIER;
            break;
          }
          case CODE_POINTS.NULL: {
            this._err(ERR.unexpectedNullCharacter);
            token.systemId += REPLACEMENT_CHARACTER;
            break;
          }
          case CODE_POINTS.GREATER_THAN_SIGN: {
            this._err(ERR.abruptDoctypeSystemIdentifier);
            token.forceQuirks = true;
            this.emitCurrentDoctype(token);
            this.state = State.DATA;
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInDoctype);
            token.forceQuirks = true;
            this.emitCurrentDoctype(token);
            this._emitEOFToken();
            break;
          }
          default: {
            token.systemId += String.fromCodePoint(cp);
          }
        }
      }
      // DOCTYPE system identifier (single-quoted) state
      //------------------------------------------------------------------
      _stateDoctypeSystemIdentifierSingleQuoted(cp) {
        const token = this.currentToken;
        switch (cp) {
          case CODE_POINTS.APOSTROPHE: {
            this.state = State.AFTER_DOCTYPE_SYSTEM_IDENTIFIER;
            break;
          }
          case CODE_POINTS.NULL: {
            this._err(ERR.unexpectedNullCharacter);
            token.systemId += REPLACEMENT_CHARACTER;
            break;
          }
          case CODE_POINTS.GREATER_THAN_SIGN: {
            this._err(ERR.abruptDoctypeSystemIdentifier);
            token.forceQuirks = true;
            this.emitCurrentDoctype(token);
            this.state = State.DATA;
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInDoctype);
            token.forceQuirks = true;
            this.emitCurrentDoctype(token);
            this._emitEOFToken();
            break;
          }
          default: {
            token.systemId += String.fromCodePoint(cp);
          }
        }
      }
      // After DOCTYPE system identifier state
      //------------------------------------------------------------------
      _stateAfterDoctypeSystemIdentifier(cp) {
        const token = this.currentToken;
        switch (cp) {
          case CODE_POINTS.SPACE:
          case CODE_POINTS.LINE_FEED:
          case CODE_POINTS.TABULATION:
          case CODE_POINTS.FORM_FEED: {
            break;
          }
          case CODE_POINTS.GREATER_THAN_SIGN: {
            this.emitCurrentDoctype(token);
            this.state = State.DATA;
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInDoctype);
            token.forceQuirks = true;
            this.emitCurrentDoctype(token);
            this._emitEOFToken();
            break;
          }
          default: {
            this._err(ERR.unexpectedCharacterAfterDoctypeSystemIdentifier);
            this.state = State.BOGUS_DOCTYPE;
            this._stateBogusDoctype(cp);
          }
        }
      }
      // Bogus DOCTYPE state
      //------------------------------------------------------------------
      _stateBogusDoctype(cp) {
        const token = this.currentToken;
        switch (cp) {
          case CODE_POINTS.GREATER_THAN_SIGN: {
            this.emitCurrentDoctype(token);
            this.state = State.DATA;
            break;
          }
          case CODE_POINTS.NULL: {
            this._err(ERR.unexpectedNullCharacter);
            break;
          }
          case CODE_POINTS.EOF: {
            this.emitCurrentDoctype(token);
            this._emitEOFToken();
            break;
          }
          default:
        }
      }
      // CDATA section state
      //------------------------------------------------------------------
      _stateCdataSection(cp) {
        switch (cp) {
          case CODE_POINTS.RIGHT_SQUARE_BRACKET: {
            this.state = State.CDATA_SECTION_BRACKET;
            break;
          }
          case CODE_POINTS.EOF: {
            this._err(ERR.eofInCdata);
            this._emitEOFToken();
            break;
          }
          default: {
            this._emitCodePoint(cp);
          }
        }
      }
      // CDATA section bracket state
      //------------------------------------------------------------------
      _stateCdataSectionBracket(cp) {
        if (cp === CODE_POINTS.RIGHT_SQUARE_BRACKET) {
          this.state = State.CDATA_SECTION_END;
        } else {
          this._emitChars("]");
          this.state = State.CDATA_SECTION;
          this._stateCdataSection(cp);
        }
      }
      // CDATA section end state
      //------------------------------------------------------------------
      _stateCdataSectionEnd(cp) {
        switch (cp) {
          case CODE_POINTS.GREATER_THAN_SIGN: {
            this.state = State.DATA;
            break;
          }
          case CODE_POINTS.RIGHT_SQUARE_BRACKET: {
            this._emitChars("]");
            break;
          }
          default: {
            this._emitChars("]]");
            this.state = State.CDATA_SECTION;
            this._stateCdataSection(cp);
          }
        }
      }
      // Character reference state
      //------------------------------------------------------------------
      _stateCharacterReference() {
        let length = this.entityDecoder.write(this.preprocessor.html, this.preprocessor.pos);
        if (length < 0) {
          if (this.preprocessor.lastChunkWritten) {
            length = this.entityDecoder.end();
          } else {
            this.active = false;
            this.preprocessor.pos = this.preprocessor.html.length - 1;
            this.consumedAfterSnapshot = 0;
            this.preprocessor.endOfChunkHit = true;
            return;
          }
        }
        if (length === 0) {
          this.preprocessor.pos = this.entityStartPos;
          this._flushCodePointConsumedAsCharacterReference(CODE_POINTS.AMPERSAND);
          this.state = !this._isCharacterReferenceInAttribute() && isAsciiAlphaNumeric2(this.preprocessor.peek(1)) ? State.AMBIGUOUS_AMPERSAND : this.returnState;
        } else {
          this.state = this.returnState;
        }
      }
      // Ambiguos ampersand state
      //------------------------------------------------------------------
      _stateAmbiguousAmpersand(cp) {
        if (isAsciiAlphaNumeric2(cp)) {
          this._flushCodePointConsumedAsCharacterReference(cp);
        } else {
          if (cp === CODE_POINTS.SEMICOLON) {
            this._err(ERR.unknownNamedCharacterReference);
          }
          this.state = this.returnState;
          this._callState(cp);
        }
      }
    };
  }
});

// ../../node_modules/parse5/dist/parser/open-element-stack.js
var IMPLICIT_END_TAG_REQUIRED, IMPLICIT_END_TAG_REQUIRED_THOROUGHLY, SCOPING_ELEMENTS_HTML, SCOPING_ELEMENTS_HTML_LIST, SCOPING_ELEMENTS_HTML_BUTTON, SCOPING_ELEMENTS_MATHML, SCOPING_ELEMENTS_SVG, TABLE_ROW_CONTEXT, TABLE_BODY_CONTEXT, TABLE_CONTEXT, TABLE_CELLS;
var init_open_element_stack = __esm({
  "../../node_modules/parse5/dist/parser/open-element-stack.js"() {
    init_html();
    IMPLICIT_END_TAG_REQUIRED = /* @__PURE__ */ new Set([TAG_ID.DD, TAG_ID.DT, TAG_ID.LI, TAG_ID.OPTGROUP, TAG_ID.OPTION, TAG_ID.P, TAG_ID.RB, TAG_ID.RP, TAG_ID.RT, TAG_ID.RTC]);
    IMPLICIT_END_TAG_REQUIRED_THOROUGHLY = /* @__PURE__ */ new Set([
      ...IMPLICIT_END_TAG_REQUIRED,
      TAG_ID.CAPTION,
      TAG_ID.COLGROUP,
      TAG_ID.TBODY,
      TAG_ID.TD,
      TAG_ID.TFOOT,
      TAG_ID.TH,
      TAG_ID.THEAD,
      TAG_ID.TR
    ]);
    SCOPING_ELEMENTS_HTML = /* @__PURE__ */ new Set([
      TAG_ID.APPLET,
      TAG_ID.CAPTION,
      TAG_ID.HTML,
      TAG_ID.MARQUEE,
      TAG_ID.OBJECT,
      TAG_ID.TABLE,
      TAG_ID.TD,
      TAG_ID.TEMPLATE,
      TAG_ID.TH
    ]);
    SCOPING_ELEMENTS_HTML_LIST = /* @__PURE__ */ new Set([...SCOPING_ELEMENTS_HTML, TAG_ID.OL, TAG_ID.UL]);
    SCOPING_ELEMENTS_HTML_BUTTON = /* @__PURE__ */ new Set([...SCOPING_ELEMENTS_HTML, TAG_ID.BUTTON]);
    SCOPING_ELEMENTS_MATHML = /* @__PURE__ */ new Set([TAG_ID.ANNOTATION_XML, TAG_ID.MI, TAG_ID.MN, TAG_ID.MO, TAG_ID.MS, TAG_ID.MTEXT]);
    SCOPING_ELEMENTS_SVG = /* @__PURE__ */ new Set([TAG_ID.DESC, TAG_ID.FOREIGN_OBJECT, TAG_ID.TITLE]);
    TABLE_ROW_CONTEXT = /* @__PURE__ */ new Set([TAG_ID.TR, TAG_ID.TEMPLATE, TAG_ID.HTML]);
    TABLE_BODY_CONTEXT = /* @__PURE__ */ new Set([TAG_ID.TBODY, TAG_ID.TFOOT, TAG_ID.THEAD, TAG_ID.TEMPLATE, TAG_ID.HTML]);
    TABLE_CONTEXT = /* @__PURE__ */ new Set([TAG_ID.TABLE, TAG_ID.TEMPLATE, TAG_ID.HTML]);
    TABLE_CELLS = /* @__PURE__ */ new Set([TAG_ID.TD, TAG_ID.TH]);
  }
});

// ../../node_modules/parse5/dist/parser/formatting-element-list.js
var EntryType, MARKER;
var init_formatting_element_list = __esm({
  "../../node_modules/parse5/dist/parser/formatting-element-list.js"() {
    (function(EntryType2) {
      EntryType2[EntryType2["Marker"] = 0] = "Marker";
      EntryType2[EntryType2["Element"] = 1] = "Element";
    })(EntryType || (EntryType = {}));
    MARKER = { type: EntryType.Marker };
  }
});

// ../../node_modules/parse5/dist/tree-adapters/default.js
var init_default = __esm({
  "../../node_modules/parse5/dist/tree-adapters/default.js"() {
    init_html();
  }
});

// ../../node_modules/parse5/dist/common/doctype.js
var QUIRKS_MODE_PUBLIC_ID_PREFIXES, QUIRKS_MODE_NO_SYSTEM_ID_PUBLIC_ID_PREFIXES, LIMITED_QUIRKS_PUBLIC_ID_PREFIXES, LIMITED_QUIRKS_WITH_SYSTEM_ID_PUBLIC_ID_PREFIXES;
var init_doctype = __esm({
  "../../node_modules/parse5/dist/common/doctype.js"() {
    init_html();
    QUIRKS_MODE_PUBLIC_ID_PREFIXES = [
      "+//silmaril//dtd html pro v0r11 19970101//",
      "-//as//dtd html 3.0 aswedit + extensions//",
      "-//advasoft ltd//dtd html 3.0 aswedit + extensions//",
      "-//ietf//dtd html 2.0 level 1//",
      "-//ietf//dtd html 2.0 level 2//",
      "-//ietf//dtd html 2.0 strict level 1//",
      "-//ietf//dtd html 2.0 strict level 2//",
      "-//ietf//dtd html 2.0 strict//",
      "-//ietf//dtd html 2.0//",
      "-//ietf//dtd html 2.1e//",
      "-//ietf//dtd html 3.0//",
      "-//ietf//dtd html 3.2 final//",
      "-//ietf//dtd html 3.2//",
      "-//ietf//dtd html 3//",
      "-//ietf//dtd html level 0//",
      "-//ietf//dtd html level 1//",
      "-//ietf//dtd html level 2//",
      "-//ietf//dtd html level 3//",
      "-//ietf//dtd html strict level 0//",
      "-//ietf//dtd html strict level 1//",
      "-//ietf//dtd html strict level 2//",
      "-//ietf//dtd html strict level 3//",
      "-//ietf//dtd html strict//",
      "-//ietf//dtd html//",
      "-//metrius//dtd metrius presentational//",
      "-//microsoft//dtd internet explorer 2.0 html strict//",
      "-//microsoft//dtd internet explorer 2.0 html//",
      "-//microsoft//dtd internet explorer 2.0 tables//",
      "-//microsoft//dtd internet explorer 3.0 html strict//",
      "-//microsoft//dtd internet explorer 3.0 html//",
      "-//microsoft//dtd internet explorer 3.0 tables//",
      "-//netscape comm. corp.//dtd html//",
      "-//netscape comm. corp.//dtd strict html//",
      "-//o'reilly and associates//dtd html 2.0//",
      "-//o'reilly and associates//dtd html extended 1.0//",
      "-//o'reilly and associates//dtd html extended relaxed 1.0//",
      "-//sq//dtd html 2.0 hotmetal + extensions//",
      "-//softquad software//dtd hotmetal pro 6.0::19990601::extensions to html 4.0//",
      "-//softquad//dtd hotmetal pro 4.0::19971010::extensions to html 4.0//",
      "-//spyglass//dtd html 2.0 extended//",
      "-//sun microsystems corp.//dtd hotjava html//",
      "-//sun microsystems corp.//dtd hotjava strict html//",
      "-//w3c//dtd html 3 1995-03-24//",
      "-//w3c//dtd html 3.2 draft//",
      "-//w3c//dtd html 3.2 final//",
      "-//w3c//dtd html 3.2//",
      "-//w3c//dtd html 3.2s draft//",
      "-//w3c//dtd html 4.0 frameset//",
      "-//w3c//dtd html 4.0 transitional//",
      "-//w3c//dtd html experimental 19960712//",
      "-//w3c//dtd html experimental 970421//",
      "-//w3c//dtd w3 html//",
      "-//w3o//dtd w3 html 3.0//",
      "-//webtechs//dtd mozilla html 2.0//",
      "-//webtechs//dtd mozilla html//"
    ];
    QUIRKS_MODE_NO_SYSTEM_ID_PUBLIC_ID_PREFIXES = [
      ...QUIRKS_MODE_PUBLIC_ID_PREFIXES,
      "-//w3c//dtd html 4.01 frameset//",
      "-//w3c//dtd html 4.01 transitional//"
    ];
    LIMITED_QUIRKS_PUBLIC_ID_PREFIXES = ["-//w3c//dtd xhtml 1.0 frameset//", "-//w3c//dtd xhtml 1.0 transitional//"];
    LIMITED_QUIRKS_WITH_SYSTEM_ID_PUBLIC_ID_PREFIXES = [
      ...LIMITED_QUIRKS_PUBLIC_ID_PREFIXES,
      "-//w3c//dtd html 4.01 frameset//",
      "-//w3c//dtd html 4.01 transitional//"
    ];
  }
});

// ../../node_modules/parse5/dist/common/foreign-content.js
var SVG_ATTRS_ADJUSTMENT_MAP, XML_ATTRS_ADJUSTMENT_MAP, SVG_TAG_NAMES_ADJUSTMENT_MAP, EXITS_FOREIGN_CONTENT;
var init_foreign_content = __esm({
  "../../node_modules/parse5/dist/common/foreign-content.js"() {
    init_html();
    SVG_ATTRS_ADJUSTMENT_MAP = new Map([
      "attributeName",
      "attributeType",
      "baseFrequency",
      "baseProfile",
      "calcMode",
      "clipPathUnits",
      "diffuseConstant",
      "edgeMode",
      "filterUnits",
      "glyphRef",
      "gradientTransform",
      "gradientUnits",
      "kernelMatrix",
      "kernelUnitLength",
      "keyPoints",
      "keySplines",
      "keyTimes",
      "lengthAdjust",
      "limitingConeAngle",
      "markerHeight",
      "markerUnits",
      "markerWidth",
      "maskContentUnits",
      "maskUnits",
      "numOctaves",
      "pathLength",
      "patternContentUnits",
      "patternTransform",
      "patternUnits",
      "pointsAtX",
      "pointsAtY",
      "pointsAtZ",
      "preserveAlpha",
      "preserveAspectRatio",
      "primitiveUnits",
      "refX",
      "refY",
      "repeatCount",
      "repeatDur",
      "requiredExtensions",
      "requiredFeatures",
      "specularConstant",
      "specularExponent",
      "spreadMethod",
      "startOffset",
      "stdDeviation",
      "stitchTiles",
      "surfaceScale",
      "systemLanguage",
      "tableValues",
      "targetX",
      "targetY",
      "textLength",
      "viewBox",
      "viewTarget",
      "xChannelSelector",
      "yChannelSelector",
      "zoomAndPan"
    ].map((attr) => [attr.toLowerCase(), attr]));
    XML_ATTRS_ADJUSTMENT_MAP = /* @__PURE__ */ new Map([
      ["xlink:actuate", { prefix: "xlink", name: "actuate", namespace: NS.XLINK }],
      ["xlink:arcrole", { prefix: "xlink", name: "arcrole", namespace: NS.XLINK }],
      ["xlink:href", { prefix: "xlink", name: "href", namespace: NS.XLINK }],
      ["xlink:role", { prefix: "xlink", name: "role", namespace: NS.XLINK }],
      ["xlink:show", { prefix: "xlink", name: "show", namespace: NS.XLINK }],
      ["xlink:title", { prefix: "xlink", name: "title", namespace: NS.XLINK }],
      ["xlink:type", { prefix: "xlink", name: "type", namespace: NS.XLINK }],
      ["xml:lang", { prefix: "xml", name: "lang", namespace: NS.XML }],
      ["xml:space", { prefix: "xml", name: "space", namespace: NS.XML }],
      ["xmlns", { prefix: "", name: "xmlns", namespace: NS.XMLNS }],
      ["xmlns:xlink", { prefix: "xmlns", name: "xlink", namespace: NS.XMLNS }]
    ]);
    SVG_TAG_NAMES_ADJUSTMENT_MAP = new Map([
      "altGlyph",
      "altGlyphDef",
      "altGlyphItem",
      "animateColor",
      "animateMotion",
      "animateTransform",
      "clipPath",
      "feBlend",
      "feColorMatrix",
      "feComponentTransfer",
      "feComposite",
      "feConvolveMatrix",
      "feDiffuseLighting",
      "feDisplacementMap",
      "feDistantLight",
      "feFlood",
      "feFuncA",
      "feFuncB",
      "feFuncG",
      "feFuncR",
      "feGaussianBlur",
      "feImage",
      "feMerge",
      "feMergeNode",
      "feMorphology",
      "feOffset",
      "fePointLight",
      "feSpecularLighting",
      "feSpotLight",
      "feTile",
      "feTurbulence",
      "foreignObject",
      "glyphRef",
      "linearGradient",
      "radialGradient",
      "textPath"
    ].map((tn) => [tn.toLowerCase(), tn]));
    EXITS_FOREIGN_CONTENT = /* @__PURE__ */ new Set([
      TAG_ID.B,
      TAG_ID.BIG,
      TAG_ID.BLOCKQUOTE,
      TAG_ID.BODY,
      TAG_ID.BR,
      TAG_ID.CENTER,
      TAG_ID.CODE,
      TAG_ID.DD,
      TAG_ID.DIV,
      TAG_ID.DL,
      TAG_ID.DT,
      TAG_ID.EM,
      TAG_ID.EMBED,
      TAG_ID.H1,
      TAG_ID.H2,
      TAG_ID.H3,
      TAG_ID.H4,
      TAG_ID.H5,
      TAG_ID.H6,
      TAG_ID.HEAD,
      TAG_ID.HR,
      TAG_ID.I,
      TAG_ID.IMG,
      TAG_ID.LI,
      TAG_ID.LISTING,
      TAG_ID.MENU,
      TAG_ID.META,
      TAG_ID.NOBR,
      TAG_ID.OL,
      TAG_ID.P,
      TAG_ID.PRE,
      TAG_ID.RUBY,
      TAG_ID.S,
      TAG_ID.SMALL,
      TAG_ID.SPAN,
      TAG_ID.STRONG,
      TAG_ID.STRIKE,
      TAG_ID.SUB,
      TAG_ID.SUP,
      TAG_ID.TABLE,
      TAG_ID.TT,
      TAG_ID.U,
      TAG_ID.UL,
      TAG_ID.VAR
    ]);
  }
});

// ../../node_modules/parse5/dist/parser/index.js
var InsertionMode, TABLE_STRUCTURE_TAGS, TABLE_VOID_ELEMENTS;
var init_parser = __esm({
  "../../node_modules/parse5/dist/parser/index.js"() {
    init_tokenizer();
    init_open_element_stack();
    init_formatting_element_list();
    init_default();
    init_doctype();
    init_foreign_content();
    init_error_codes();
    init_unicode();
    init_html();
    init_token();
    (function(InsertionMode2) {
      InsertionMode2[InsertionMode2["INITIAL"] = 0] = "INITIAL";
      InsertionMode2[InsertionMode2["BEFORE_HTML"] = 1] = "BEFORE_HTML";
      InsertionMode2[InsertionMode2["BEFORE_HEAD"] = 2] = "BEFORE_HEAD";
      InsertionMode2[InsertionMode2["IN_HEAD"] = 3] = "IN_HEAD";
      InsertionMode2[InsertionMode2["IN_HEAD_NO_SCRIPT"] = 4] = "IN_HEAD_NO_SCRIPT";
      InsertionMode2[InsertionMode2["AFTER_HEAD"] = 5] = "AFTER_HEAD";
      InsertionMode2[InsertionMode2["IN_BODY"] = 6] = "IN_BODY";
      InsertionMode2[InsertionMode2["TEXT"] = 7] = "TEXT";
      InsertionMode2[InsertionMode2["IN_TABLE"] = 8] = "IN_TABLE";
      InsertionMode2[InsertionMode2["IN_TABLE_TEXT"] = 9] = "IN_TABLE_TEXT";
      InsertionMode2[InsertionMode2["IN_CAPTION"] = 10] = "IN_CAPTION";
      InsertionMode2[InsertionMode2["IN_COLUMN_GROUP"] = 11] = "IN_COLUMN_GROUP";
      InsertionMode2[InsertionMode2["IN_TABLE_BODY"] = 12] = "IN_TABLE_BODY";
      InsertionMode2[InsertionMode2["IN_ROW"] = 13] = "IN_ROW";
      InsertionMode2[InsertionMode2["IN_CELL"] = 14] = "IN_CELL";
      InsertionMode2[InsertionMode2["IN_SELECT"] = 15] = "IN_SELECT";
      InsertionMode2[InsertionMode2["IN_SELECT_IN_TABLE"] = 16] = "IN_SELECT_IN_TABLE";
      InsertionMode2[InsertionMode2["IN_TEMPLATE"] = 17] = "IN_TEMPLATE";
      InsertionMode2[InsertionMode2["AFTER_BODY"] = 18] = "AFTER_BODY";
      InsertionMode2[InsertionMode2["IN_FRAMESET"] = 19] = "IN_FRAMESET";
      InsertionMode2[InsertionMode2["AFTER_FRAMESET"] = 20] = "AFTER_FRAMESET";
      InsertionMode2[InsertionMode2["AFTER_AFTER_BODY"] = 21] = "AFTER_AFTER_BODY";
      InsertionMode2[InsertionMode2["AFTER_AFTER_FRAMESET"] = 22] = "AFTER_AFTER_FRAMESET";
    })(InsertionMode || (InsertionMode = {}));
    TABLE_STRUCTURE_TAGS = /* @__PURE__ */ new Set([TAG_ID.TABLE, TAG_ID.TBODY, TAG_ID.TFOOT, TAG_ID.THEAD, TAG_ID.TR]);
    TABLE_VOID_ELEMENTS = /* @__PURE__ */ new Set([TAG_ID.CAPTION, TAG_ID.COL, TAG_ID.COLGROUP, TAG_ID.TBODY, TAG_ID.TD, TAG_ID.TFOOT, TAG_ID.TH, TAG_ID.THEAD, TAG_ID.TR]);
  }
});

// ../../node_modules/parse5/dist/serializer/index.js
var VOID_ELEMENTS;
var init_serializer = __esm({
  "../../node_modules/parse5/dist/serializer/index.js"() {
    init_html();
    init_default();
    VOID_ELEMENTS = /* @__PURE__ */ new Set([
      TAG_NAMES.AREA,
      TAG_NAMES.BASE,
      TAG_NAMES.BASEFONT,
      TAG_NAMES.BGSOUND,
      TAG_NAMES.BR,
      TAG_NAMES.COL,
      TAG_NAMES.EMBED,
      TAG_NAMES.FRAME,
      TAG_NAMES.HR,
      TAG_NAMES.IMG,
      TAG_NAMES.INPUT,
      TAG_NAMES.KEYGEN,
      TAG_NAMES.LINK,
      TAG_NAMES.META,
      TAG_NAMES.PARAM,
      TAG_NAMES.SOURCE,
      TAG_NAMES.TRACK,
      TAG_NAMES.WBR
    ]);
  }
});

// ../../node_modules/parse5/dist/index.js
var init_dist = __esm({
  "../../node_modules/parse5/dist/index.js"() {
    init_parser();
    init_default();
    init_parser();
    init_serializer();
    init_error_codes();
    init_foreign_content();
    init_html();
    init_token();
    init_tokenizer();
  }
});

// src/cli-errors.ts
import { randomBytes } from "node:crypto";

// src/safe-http.ts
import { lookup } from "node:dns/promises";
import { isIP } from "node:net";
var CLI_USER_AGENT = "KeyGEO-CLI/1.0 (+https://www.keygeo.cn)";
var MAX_RESPONSE_BYTES = 2 * 1024 * 1024;
var MAX_REDIRECT_HOPS = 5;
var SafeHttpError = class extends Error {
  code;
  constructor(code, message) {
    super(message);
    this.name = "SafeHttpError";
    this.code = code;
  }
};
var BLOCKED_METADATA_HOSTS = /* @__PURE__ */ new Set([
  "metadata.google.internal",
  "metadata.goog",
  "metadata.azure.internal",
  "instance-data"
]);
function isLoopbackIp(ip) {
  const lower = ip.toLowerCase();
  if (lower === "::1" || lower === "0:0:0:0:0:0:0:1") return true;
  if (lower.startsWith("::ffff:")) {
    return isLoopbackIp(lower.slice(7));
  }
  const v4 = lower.split(".").map(Number);
  if (v4.length === 4 && v4.every((n) => Number.isInteger(n) && n >= 0 && n <= 255)) {
    return v4[0] === 127;
  }
  return false;
}
function isBlockedIpAddress(ip, allowLocalhost) {
  const lower = ip.toLowerCase().trim();
  if (lower.startsWith("::ffff:")) {
    return isBlockedIpAddress(lower.slice(7), allowLocalhost);
  }
  if (isLoopbackIp(lower)) {
    return allowLocalhost ? null : "\u9ED8\u8BA4\u7981\u6B62\u8BBF\u95EE\u672C\u673A\u56DE\u73AF\u5730\u5740\uFF08\u5982\u9700\u6D4B\u8BD5\u672C\u5730\u5F00\u53D1\u670D\u8BF7\u663E\u5F0F\u4F20\u5165 --allow-localhost\uFF09";
  }
  const v4 = lower.split(".").map(Number);
  if (v4.length === 4 && v4.every((n) => Number.isInteger(n) && n >= 0 && n <= 255)) {
    const [a, b] = v4;
    if (a === 0) return "\u7981\u6B62\u8BBF\u95EE 0.0.0.0/8 \u4FDD\u7559\u7F51\u6BB5";
    if (a === 10) return "\u7981\u6B62\u8BBF\u95EE\u5185\u7F51\u79C1\u6709\u5730\u5740 10.0.0.0/8";
    if (a === 100 && b >= 64 && b <= 127) return "\u7981\u6B62\u8BBF\u95EE\u8FD0\u8425\u5546\u4FDD\u7559\u7F51\u6BB5 100.64.0.0/10";
    if (a === 169 && b === 254) return "\u7981\u6B62\u8BBF\u95EE\u4E91\u5143\u6570\u636E\u4E0E\u94FE\u8DEF\u672C\u5730\u5730\u5740 169.254.0.0/16";
    if (a === 172 && b >= 16 && b <= 31) return "\u7981\u6B62\u8BBF\u95EE\u5185\u7F51\u79C1\u6709\u5730\u5740 172.16.0.0/12";
    if (a === 192 && b === 168) return "\u7981\u6B62\u8BBF\u95EE\u5185\u7F51\u79C1\u6709\u5730\u5740 192.168.0.0/16";
    if (a === 192 && b === 0 && v4[2] === 0) return "\u7981\u6B62\u8BBF\u95EE\u4FDD\u7559\u7F51\u6BB5 192.0.0.0/24";
    if (a >= 224) return "\u7981\u6B62\u8BBF\u95EE\u7EC4\u64AD\u6216\u4FDD\u7559\u5730\u5740";
    return null;
  }
  if (lower === "::" || lower === "0:0:0:0:0:0:0:0") return "\u7981\u6B62\u8BBF\u95EE\u672A\u6307\u5B9A IPv6 \u5730\u5740";
  if (lower.startsWith("fe80:") || lower.startsWith("fe9") || lower.startsWith("fea") || lower.startsWith("feb")) {
    return "\u7981\u6B62\u8BBF\u95EE IPv6 \u94FE\u8DEF\u672C\u5730\u5730\u5740 fe80::/10";
  }
  if (lower.startsWith("fc") || lower.startsWith("fd")) {
    return "\u7981\u6B62\u8BBF\u95EE IPv6 \u79C1\u6709\u7F51\u6BB5\u4E0E\u4E91\u5143\u6570\u636E\u5730\u5740 fc00::/7";
  }
  if (lower.startsWith("ff")) return "\u7981\u6B62\u8BBF\u95EE IPv6 \u7EC4\u64AD\u5730\u5740";
  return null;
}
async function validateSafeTargetUrl(rawUrl, options = {}) {
  const allowLocalhost = Boolean(options.allowLocalhost);
  const trimmed = rawUrl.trim();
  if (!trimmed) {
    throw new SafeHttpError("INVALID_URL", "URL \u4E0D\u80FD\u4E3A\u7A7A");
  }
  let parsed;
  try {
    parsed = new URL(trimmed);
  } catch {
    throw new SafeHttpError("INVALID_URL", `URL \u683C\u5F0F\u65E0\u6548\uFF1A${trimmed}`);
  }
  if (parsed.protocol !== "http:" && parsed.protocol !== "https:") {
    throw new SafeHttpError("FORBIDDEN_PROTOCOL", `\u4EC5\u5141\u8BB8 http/https \u534F\u8BAE\uFF08\u5F53\u524D\u4E3A ${parsed.protocol}\uFF09`);
  }
  if (parsed.username || parsed.password) {
    throw new SafeHttpError("FORBIDDEN_CREDENTIALS", "\u7981\u6B62\u5728 URL \u4E2D\u5D4C\u5165\u8D26\u53F7\u6216\u5BC6\u7801");
  }
  const host = parsed.hostname.toLowerCase().replace(/^\[|\]$/g, "").replace(/\.$/, "");
  if (!host) {
    throw new SafeHttpError("INVALID_URL", "\u7F3A\u5C11\u6709\u6548\u4E3B\u673A\u540D");
  }
  if (BLOCKED_METADATA_HOSTS.has(host)) {
    throw new SafeHttpError("SSRF_BLOCKED", `\u7981\u6B62\u8BBF\u95EE\u4E91\u5143\u6570\u636E\u57DF\u540D\uFF1A${host}`);
  }
  if (host === "localhost" || host.endsWith(".localhost")) {
    if (!allowLocalhost) {
      throw new SafeHttpError(
        "SSRF_LOCALHOST_BLOCKED",
        "\u9ED8\u8BA4\u7981\u6B62\u8BBF\u95EE localhost\uFF08\u5982\u9700\u68C0\u67E5\u672C\u5730\u5F00\u53D1\u670D\u8BF7\u663E\u5F0F\u4F20\u5165 --allow-localhost\uFF09"
      );
    }
    return parsed;
  }
  if (host.endsWith(".internal") || host.endsWith(".local")) {
    throw new SafeHttpError("SSRF_BLOCKED", `\u7981\u6B62\u8BBF\u95EE\u5185\u7F51\u57DF\u540D\uFF1A${host}`);
  }
  if (isIP(host)) {
    const blockedReason = isBlockedIpAddress(host, allowLocalhost);
    if (blockedReason) {
      throw new SafeHttpError("SSRF_BLOCKED", blockedReason);
    }
    return parsed;
  }
  let resolved;
  try {
    resolved = await lookup(host, { all: true });
  } catch {
    throw new SafeHttpError("DNS_FAILED", `\u57DF\u540D\u89E3\u6790\u5931\u8D25\uFF1A${host}`);
  }
  if (!resolved.length) {
    throw new SafeHttpError("DNS_FAILED", `\u672A\u89E3\u6790\u5230\u6709\u6548 IP\uFF1A${host}`);
  }
  for (const entry of resolved) {
    const blockedReason = isBlockedIpAddress(entry.address, allowLocalhost);
    if (blockedReason) {
      throw new SafeHttpError("SSRF_BLOCKED", `${host} \u89E3\u6790\u5230\u53D7\u9650\u5730\u5740 ${entry.address}\uFF08${blockedReason}\uFF09`);
    }
  }
  return parsed;
}
async function readBoundedText(response, maxBytes) {
  if (!response.body) {
    return { text: "", truncated: false };
  }
  const reader = response.body.getReader();
  const chunks = [];
  let total = 0;
  let truncated = false;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      if (!value) continue;
      if (total + value.byteLength > maxBytes) {
        const remain = maxBytes - total;
        if (remain > 0) chunks.push(value.subarray(0, remain));
        truncated = true;
        await reader.cancel().catch(() => {
        });
        break;
      }
      chunks.push(value);
      total += value.byteLength;
    }
  } finally {
    reader.releaseLock();
  }
  return { text: Buffer.concat(chunks).toString("utf8"), truncated };
}
async function safeCliFetch(rawUrl, options = {}) {
  const timeoutMs = options.timeoutMs ?? 12e3;
  const maxBytes = options.maxBytes ?? MAX_RESPONSE_BYTES;
  const method = options.method ?? "GET";
  const allowLocalhost = Boolean(options.allowLocalhost);
  const userAgent = options.userAgent ?? CLI_USER_AGENT;
  let currentUrl = (await validateSafeTargetUrl(rawUrl, { allowLocalhost })).toString();
  for (let hop = 0; hop <= MAX_REDIRECT_HOPS; hop += 1) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    const signal = options.signal ? AbortSignal.any([controller.signal, options.signal]) : controller.signal;
    try {
      const response = await fetch(currentUrl, {
        method,
        redirect: "manual",
        signal,
        headers: {
          "User-Agent": userAgent,
          Accept: "text/html,application/xhtml+xml,application/xml,application/json,text/plain;q=0.9,*/*;q=0.5",
          "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8"
        }
      });
      if (response.status >= 300 && response.status < 400) {
        const location = response.headers.get("location");
        if (location && hop < MAX_REDIRECT_HOPS) {
          const next = new URL(location, currentUrl).toString();
          currentUrl = (await validateSafeTargetUrl(next, { allowLocalhost })).toString();
          await response.body?.cancel().catch(() => {
          });
          continue;
        }
      }
      const { text, truncated } = method === "HEAD" ? { text: "", truncated: false } : await readBoundedText(response, maxBytes);
      return {
        url: rawUrl,
        finalUrl: currentUrl,
        status: response.status,
        headers: response.headers,
        bodyText: text,
        truncated
      };
    } catch (error) {
      if (error instanceof SafeHttpError) throw error;
      if (controller.signal.aborted) {
        throw new SafeHttpError("TIMEOUT", `\u8BF7\u6C42\u8D85\u65F6\uFF08${timeoutMs}ms\uFF09\uFF1A${currentUrl}`);
      }
      throw new SafeHttpError("FETCH_FAILED", error instanceof Error ? error.message : String(error));
    } finally {
      clearTimeout(timer);
    }
  }
  throw new SafeHttpError("TOO_MANY_REDIRECTS", `\u91CD\u5B9A\u5411\u6B21\u6570\u8D85\u8FC7\u4E0A\u9650\uFF08${MAX_REDIRECT_HOPS} \u6B21\uFF09`);
}

// src/cli-errors.ts
var KeygeoCliError = class extends Error {
  code;
  errClass;
  hint;
  constructor(options) {
    super(options.message);
    this.name = "KeygeoCliError";
    this.code = options.code;
    this.errClass = options.errClass;
    this.hint = options.hint;
  }
};
var USER_SAFE_HTTP_CODES = {
  INVALID_URL: "\u8BF7\u68C0\u67E5\u76EE\u6807 URL \u683C\u5F0F\uFF08\u4F8B\u5982 https://example.com\uFF09\uFF0C\u6216\u4F7F\u7528 --file \u68C0\u67E5\u672C\u5730 HTML \u6587\u4EF6\u3002",
  FORBIDDEN_PROTOCOL: "\u4EC5\u652F\u6301 http:// \u6216 https:// \u534F\u8BAE\uFF0C\u8BF7\u79FB\u9664\u975E\u6CD5\u534F\u8BAE\u5934\u540E\u91CD\u8BD5\u3002",
  FORBIDDEN_CREDENTIALS: "\u8BF7\u79FB\u9664 URL \u4E2D\u5185\u5D4C\u7684\u7528\u6237\u540D\u4E0E\u5BC6\u7801\u51ED\u636E\u540E\u91CD\u8BD5\u3002",
  SSRF_BLOCKED: "\u76EE\u6807\u6307\u5411\u5185\u7F51\u3001\u4FDD\u7559\u7F51\u6BB5\u6216\u4E91\u5143\u6570\u636E\u5730\u5740\uFF0C\u5DF2\u88AB SSRF \u5B89\u5168\u8FB9\u754C\u62E6\u622A\u3002",
  SSRF_LOCALHOST_BLOCKED: "\u5982\u9700\u68C0\u67E5\u672C\u673A\u5F00\u53D1\u670D\uFF0C\u8BF7\u663E\u5F0F\u8FFD\u52A0 --allow-localhost \u53C2\u6570\u3002",
  EMPTY_URLS: "\u8BF7\u68C0\u67E5 sitemap.xml \u4E2D\u662F\u5426\u5305\u542B\u6709\u6548 <loc> \u6761\u76EE\uFF0C\u6216\u901A\u8FC7 --urls \u4F20\u5165\u5F85\u63A8\u9001\u94FE\u63A5\u3002",
  MIXED_ORIGINS: "\u8BF7\u786E\u4FDD\u5355\u6B21\u63A8\u9001\u6216\u626B\u63CF\u7684\u6240\u6709\u94FE\u63A5\u5C5E\u4E8E\u540C\u4E00\u7AD9\u70B9\u57DF\u540D\u3002",
  MISSING_INDEXNOW_KEY: "\u8BF7\u901A\u8FC7 --indexnow-key \u6216\u73AF\u5883\u53D8\u91CF INDEXNOW_KEY \u63D0\u4F9B IndexNow \u5BC6\u94A5\u3002",
  MISSING_BAIDU_TOKEN: "\u8BF7\u901A\u8FC7 --baidu-token \u6216\u73AF\u5883\u53D8\u91CF BAIDU_PUSH_TOKEN \u63D0\u4F9B\u767E\u5EA6\u63A8\u9001 token\u3002",
  INVALID_SITEMAP_FILE: "\u8BF7\u786E\u8BA4\u672C\u5730 sitemap \u6587\u4EF6\u8DEF\u5F84\u5B58\u5728\u4E14\u5305\u542B\u6709\u6548 XML \u5185\u5BB9\u3002",
  INVALID_PUSH_ENDPOINT: "\u63A8\u9001\u7AEF\u70B9\u5730\u5740\u65E0\u6548\uFF0C\u8BF7\u68C0\u67E5\u81EA\u5B9A\u4E49\u7AEF\u70B9\u53C2\u6570\u3002",
  BAIDU_REJECTED: "\u8BF7\u6838\u5BF9\u767E\u5EA6\u7AD9\u957F\u5E73\u53F0\u4E2D\u8BE5\u7AD9\u70B9\u7684\u9A8C\u8BC1\u72B6\u6001\u3001token \u6709\u6548\u6027\u53CA\u5F53\u65E5\u63D0\u4EA4\u914D\u989D\u3002",
  INDEXNOW_REJECTED: "\u8BF7\u6838\u5BF9\u7F51\u7AD9\u6839\u76EE\u5F55 /<key>.txt \u6821\u9A8C\u6587\u4EF6\u53EF\u8BBF\u95EE\u4E14\u4E0E INDEXNOW_KEY \u4E00\u81F4\u3002"
};
function generateErrorId() {
  return `kg_${randomBytes(6).toString("hex")}`;
}
function classifyCliError(error) {
  if (error instanceof KeygeoCliError) {
    return {
      code: error.code,
      err_class: error.errClass,
      message: error.message,
      hint: error.hint,
      ...error.errClass === "system" ? { error_id: generateErrorId() } : {}
    };
  }
  if (error instanceof SafeHttpError) {
    const userHint = USER_SAFE_HTTP_CODES[error.code];
    if (userHint) {
      return {
        code: error.code,
        err_class: "user",
        message: error.message,
        hint: userHint
      };
    }
    if (error.code === "DNS_FAILED") {
      return {
        code: error.code,
        err_class: "user",
        message: error.message,
        hint: "\u8BF7\u6838\u5BF9\u57DF\u540D\u62FC\u5199\u4E0E\u516C\u7F51 DNS \u89E3\u6790\u662F\u5426\u751F\u6548\u540E\u91CD\u8BD5\u3002"
      };
    }
    if (error.code === "TIMEOUT" || error.code === "FETCH_FAILED" || error.code === "TOO_MANY_REDIRECTS") {
      return {
        code: error.code,
        err_class: "system",
        message: error.message,
        hint: "\u76EE\u6807\u7AD9\u70B9\u6216\u7F51\u7EDC\u6682\u65F6\u4E0D\u53EF\u8FBE/\u8D85\u65F6\uFF0C\u8BF7\u7A0D\u540E\u91CD\u8BD5\u5E76\u68C0\u67E5\u7AD9\u70B9\u670D\u52A1\u3001\u9632\u706B\u5899\u6216\u91CD\u5B9A\u5411\u914D\u7F6E\u3002",
        error_id: generateErrorId()
      };
    }
  }
  if (error && typeof error === "object" && "code" in error) {
    const sysCode = String(error.code ?? "");
    const rawMsg = error instanceof Error ? error.message : String(error);
    if (sysCode === "ENOENT") {
      return {
        code: "FILE_NOT_FOUND",
        err_class: "user",
        message: `\u627E\u4E0D\u5230\u6307\u5B9A\u6587\u4EF6\uFF1A${rawMsg}`,
        hint: "\u8BF7\u68C0\u67E5\u6587\u4EF6\u8DEF\u5F84\u62FC\u5199\u5E76\u786E\u8BA4\u6587\u4EF6\u5DF2\u5B58\u5728\u3002"
      };
    }
    if (sysCode === "EACCES" || sysCode === "EPERM") {
      return {
        code: "FILE_PERMISSION_DENIED",
        err_class: "user",
        message: `\u65E0\u6743\u8BFB\u53D6\u6216\u5199\u5165\u76EE\u6807\u6587\u4EF6\uFF1A${rawMsg}`,
        hint: "\u8BF7\u68C0\u67E5\u6587\u4EF6\u8BFB\u5199\u6743\u9650\u6216\u6539\u7528\u6709\u6743\u9650\u7684\u8F93\u51FA\u8DEF\u5F84\u3002"
      };
    }
    if (sysCode === "EISDIR") {
      return {
        code: "PATH_IS_DIRECTORY",
        err_class: "user",
        message: `\u76EE\u6807\u8DEF\u5F84\u662F\u76EE\u5F55\u800C\u975E\u6587\u4EF6\uFF1A${rawMsg}`,
        hint: "\u8BF7\u4F20\u5165\u5177\u4F53\u7684 HTML / Markdown / \u65E5\u5FD7\u6587\u4EF6\u8DEF\u5F84\uFF08\u4F8B\u5982 ./dist/index.html\uFF09\u3002"
      };
    }
  }
  const rawMessage = error instanceof Error ? error.message : String(error);
  if (/HTTP\s+40[0134]\b|token is not valid|over quota|site init fail|not_same_site|invalid key/i.test(rawMessage)) {
    return {
      code: "UPSTREAM_BUSINESS_REJECTED",
      err_class: "user",
      message: rawMessage,
      hint: "\u4E0A\u6E38\u63A5\u53E3\u8FD4\u56DE\u53C2\u6570/\u9274\u6743/\u914D\u989D\u7C7B\u62D2\u7EDD\uFF0C\u8BF7\u6838\u5BF9\u7AD9\u70B9\u9A8C\u8BC1\u72B6\u6001\u3001\u5BC6\u94A5\u6216\u914D\u989D\u540E\u518D\u63D0\u4EA4\u3002"
    };
  }
  if (/HTTP\s+5\d\d\b|ECONNRESET|ECONNREFUSED|ETIMEDOUT|ENOTFOUND|socket hang up/i.test(rawMessage)) {
    return {
      code: "UPSTREAM_SYSTEM_ERROR",
      err_class: "system",
      message: rawMessage,
      hint: "\u8FDC\u7AEF\u670D\u52A1\u6216\u7F51\u7EDC\u4E34\u65F6\u5F02\u5E38\uFF0C\u8BF7\u7A0D\u540E\u91CD\u8BD5\uFF1B\u82E5\u6301\u7EED\u590D\u73B0\u8BF7\u9644\u4E0A error_id \u6392\u67E5\u3002",
      error_id: generateErrorId()
    };
  }
  return {
    code: "INTERNAL_ERROR",
    err_class: "system",
    message: rawMessage || "\u53D1\u751F\u672A\u77E5\u9519\u8BEF",
    hint: "\u8BF7\u7A0D\u540E\u91CD\u8BD5\uFF1B\u5982\u7A33\u5B9A\u590D\u73B0\uFF0C\u8BF7\u643A\u5E26 error_id \u5728 https://github.com/wanshan9000/keygeo-cli \u63D0\u4EA4 Issue\u3002",
    error_id: generateErrorId()
  };
}
function formatCliErrorJson(structured) {
  return JSON.stringify({ ok: false, error: structured }, null, 2);
}
function formatCliErrorText(structured) {
  if (structured.err_class === "user") {
    return [
      `\u9519\u8BEF [${structured.code}]\uFF08\u7528\u6237\u4FA7\u53EF\u4FEE\u590D\uFF09\uFF1A${structured.message}`,
      `\u5EFA\u8BAE\u5904\u7406\uFF1A${structured.hint}`
    ].join("\n");
  }
  return [
    `\u9519\u8BEF [${structured.code}]\uFF08\u7CFB\u7EDF/\u7F51\u7EDC\u5F02\u5E38 \xB7 error_id=${structured.error_id ?? "unknown"}\uFF09\uFF1A${structured.message}`,
    `\u5EFA\u8BAE\u5904\u7406\uFF1A${structured.hint}`
  ].join("\n");
}

// src/log-analyzer.ts
import { createReadStream } from "node:fs";
import { createInterface } from "node:readline";
var BOT_SIGNATURES = [
  // ② 对话中用户即时触发访问
  { id: "chatgpt-user", label: "ChatGPT-User", bucket: "user_fetcher", match: /ChatGPT-User/i },
  { id: "claude-user", label: "Claude-User", bucket: "user_fetcher", match: /Claude-User/i },
  { id: "perplexity-user", label: "Perplexity-User", bucket: "user_fetcher", match: /Perplexity-User/i },
  { id: "mistral-user", label: "MistralAI-User", bucket: "user_fetcher", match: /MistralAI-User/i },
  { id: "meta-externalfetcher", label: "Meta-ExternalFetcher", bucket: "user_fetcher", match: /Meta-ExternalFetcher/i },
  // ① AI 实时检索与索引爬虫（直接影响实时 AI 搜索引用）
  { id: "oai-searchbot", label: "OAI-SearchBot", bucket: "search_crawler", match: /OAI-SearchBot/i },
  { id: "perplexitybot", label: "PerplexityBot", bucket: "search_crawler", match: /PerplexityBot/i },
  { id: "claude-searchbot", label: "Claude-SearchBot", bucket: "search_crawler", match: /Claude-SearchBot/i },
  { id: "bytespider", label: "Bytespider\uFF08\u5B57\u8282/\u8C46\u5305\uFF09", bucket: "search_crawler", match: /Bytespider/i },
  { id: "baiduspider", label: "Baiduspider\uFF08\u767E\u5EA6\uFF09", bucket: "search_crawler", match: /Baiduspider/i },
  { id: "bingbot", label: "Bingbot\uFF08\u5FC5\u5E94\uFF09", bucket: "search_crawler", match: /bingbot/i },
  { id: "sogou", label: "Sogou\uFF08\u641C\u72D7/\u817E\u8BAF\u5143\u5B9D\uFF09", bucket: "search_crawler", match: /Sogou(?:\s+(?:web|News|inst|Orion|Pic|Video))?\s*spider|SogouSpider/i },
  { id: "360spider", label: "360Spider\uFF08360\u641C\u7D22\uFF09", bucket: "search_crawler", match: /360Spider/i },
  { id: "yisouspider", label: "YisouSpider\uFF08\u795E\u9A6C/\u963F\u91CC\uFF09", bucket: "search_crawler", match: /YisouSpider/i },
  { id: "applebot", label: "Applebot", bucket: "search_crawler", match: /Applebot(?!-Extended)/i },
  // ③ 纯模型训练语料爬虫（屏蔽不影响实时搜索引用）
  { id: "gptbot", label: "GPTBot\uFF08\u8BAD\u7EC3\uFF09", bucket: "training_crawler", match: /GPTBot/i },
  { id: "claudebot", label: "ClaudeBot\uFF08\u8BAD\u7EC3\uFF09", bucket: "training_crawler", match: /ClaudeBot|anthropic-ai/i },
  { id: "ccbot", label: "CCBot\uFF08CommonCrawl\uFF09", bucket: "training_crawler", match: /CCBot/i },
  { id: "google-extended", label: "Google-Extended\uFF08\u8BAD\u7EC3\uFF09", bucket: "training_crawler", match: /Google-Extended/i },
  { id: "meta-externalagent", label: "Meta-ExternalAgent\uFF08\u8BAD\u7EC3\uFF09", bucket: "training_crawler", match: /Meta-ExternalAgent/i },
  { id: "amazonbot", label: "Amazonbot\uFF08\u8BAD\u7EC3\uFF09", bucket: "training_crawler", match: /Amazonbot/i },
  { id: "applebot-extended", label: "Applebot-Extended\uFF08\u8BAD\u7EC3\uFF09", bucket: "training_crawler", match: /Applebot-Extended/i }
];
var AI_REFERRER_PLATFORMS = [
  { id: "chatgpt", label: "ChatGPT", hosts: ["chatgpt.com", "chat.openai.com"], utmValues: ["chatgpt", "chatgpt.com", "openai"] },
  { id: "perplexity", label: "Perplexity", hosts: ["perplexity.ai", "www.perplexity.ai"], utmValues: ["perplexity", "perplexity.ai"] },
  { id: "doubao", label: "\u8C46\u5305", hosts: ["doubao.com", "www.doubao.com"], utmValues: ["doubao", "doubao.com"] },
  { id: "deepseek", label: "DeepSeek", hosts: ["deepseek.com", "chat.deepseek.com"], utmValues: ["deepseek", "deepseek.com"] },
  { id: "kimi", label: "Kimi", hosts: ["kimi.moonshot.cn", "kimi.ai", "www.kimi.com"], utmValues: ["kimi", "moonshot"] },
  { id: "yuanbao", label: "\u817E\u8BAF\u5143\u5B9D", hosts: ["yuanbao.tencent.com"], utmValues: ["yuanbao", "yuanbao.tencent.com"] },
  { id: "claude", label: "Claude", hosts: ["claude.ai"], utmValues: ["claude", "claude.ai"] },
  { id: "gemini", label: "Gemini", hosts: ["gemini.google.com"], utmValues: ["gemini"] },
  { id: "metaso", label: "\u79D8\u5854 AI \u641C\u7D22", hosts: ["metaso.cn", "www.metaso.cn"], utmValues: ["metaso"] },
  { id: "xiaohongshu", label: "\u5C0F\u7EA2\u4E66 / \u70B9\u70B9", hosts: ["xiaohongshu.com", "www.xiaohongshu.com"], utmValues: ["xiaohongshu", "xhs"] }
];
var MAX_LINE_LENGTH = 16384;
var MAX_TRACKED_PATHS = 2e4;
function normalizePath(rawUri) {
  const trimmed = rawUri.trim();
  if (!trimmed) return { path: "/", queryString: "" };
  const qIdx = trimmed.indexOf("?");
  let pathname = qIdx >= 0 ? trimmed.slice(0, qIdx) : trimmed;
  const queryString = qIdx >= 0 ? trimmed.slice(qIdx + 1, qIdx + 512) : "";
  if (/^https?:\/\//i.test(pathname)) {
    try {
      pathname = new URL(pathname).pathname || "/";
    } catch {
    }
  }
  if (!pathname.startsWith("/")) pathname = `/${pathname}`;
  return { path: pathname.slice(0, 240), queryString };
}
function parseJsonLogLine(line) {
  try {
    const obj = JSON.parse(line);
    if (!obj || typeof obj !== "object" || Array.isArray(obj)) return null;
    const rawUri = typeof obj.ClientRequestURI === "string" && obj.ClientRequestURI || typeof obj.ClientRequestPath === "string" && obj.ClientRequestPath || typeof obj.request_uri === "string" && obj.request_uri || typeof obj.path === "string" && obj.path || typeof obj.uri === "string" && obj.uri || typeof obj.url === "string" && obj.url || "";
    const rawStatus = obj.EdgeResponseStatus ?? obj.OriginResponseStatus ?? obj.status ?? obj.statusCode ?? obj.http_status;
    const status = typeof rawStatus === "number" ? rawStatus : Number(rawStatus);
    if (!Number.isInteger(status) || status < 100 || status > 599) return null;
    const userAgent = String(
      obj.ClientRequestUserAgent ?? obj.http_user_agent ?? obj.user_agent ?? obj.userAgent ?? obj.ua ?? ""
    ).slice(0, 512);
    const referer = String(
      obj.ClientRequestReferer ?? obj.http_referer ?? obj.referer ?? obj.referrer ?? ""
    ).slice(0, 512);
    const { path: path4, queryString } = normalizePath(rawUri);
    return { format: "json", path: path4, queryString, status, referer, userAgent };
  } catch {
    return null;
  }
}
function parseNginxCombinedLine(line) {
  const firstQuote = line.indexOf('"');
  if (firstQuote < 0) return null;
  const secondQuote = line.indexOf('"', firstQuote + 1);
  if (secondQuote < 0) return null;
  const requestLine = line.slice(firstQuote + 1, secondQuote).trim();
  const reqParts = requestLine.split(" ");
  if (reqParts.length < 2) return null;
  const rawUri = reqParts[1] ?? "/";
  const afterReq = line.slice(secondQuote + 1).trimStart();
  const spaceAfterStatus = afterReq.indexOf(" ");
  const statusToken = spaceAfterStatus >= 0 ? afterReq.slice(0, spaceAfterStatus) : afterReq;
  const status = Number(statusToken);
  if (!Number.isInteger(status) || status < 100 || status > 599) return null;
  let referer = "";
  let userAgent = "";
  const q3 = line.indexOf('"', secondQuote + 1);
  if (q3 >= 0) {
    const q4 = line.indexOf('"', q3 + 1);
    if (q4 >= 0) {
      referer = line.slice(q3 + 1, q4);
      const q5 = line.indexOf('"', q4 + 1);
      if (q5 >= 0) {
        const q6 = line.indexOf('"', q5 + 1);
        if (q6 >= 0) {
          userAgent = line.slice(q5 + 1, q6);
        }
      }
    }
  }
  const { path: path4, queryString } = normalizePath(rawUri);
  return {
    format: "nginx",
    path: path4,
    queryString,
    status,
    referer: referer === "-" ? "" : referer.slice(0, 512),
    userAgent: userAgent === "-" ? "" : userAgent.slice(0, 512)
  };
}
function parseLogLine(rawLine) {
  if (!rawLine) return null;
  const line = rawLine.length > MAX_LINE_LENGTH ? rawLine.slice(0, MAX_LINE_LENGTH) : rawLine;
  const trimmed = line.trim();
  if (!trimmed || trimmed.startsWith("#")) return null;
  if (trimmed.startsWith("{")) {
    return parseJsonLogLine(trimmed);
  }
  return parseNginxCombinedLine(trimmed);
}
function matchBotSignature(userAgent) {
  if (!userAgent) return null;
  for (const sig of BOT_SIGNATURES) {
    if (sig.match.test(userAgent)) return sig;
  }
  return null;
}
function matchAiReferrer(referer, queryString) {
  if (referer && /^https?:\/\//i.test(referer)) {
    try {
      const host = new URL(referer).hostname.toLowerCase();
      for (const platform of AI_REFERRER_PLATFORMS) {
        if (platform.hosts.some((h) => host === h || host.endsWith(`.${h}`))) {
          return { id: platform.id, label: platform.label };
        }
      }
    } catch {
    }
  }
  if (queryString && queryString.toLowerCase().includes("utm_source=")) {
    try {
      const utm = (new URLSearchParams(queryString).get("utm_source") ?? "").trim().toLowerCase();
      if (utm) {
        for (const platform of AI_REFERRER_PLATFORMS) {
          if (platform.utmValues.includes(utm)) {
            return { id: platform.id, label: platform.label };
          }
        }
      }
    } catch {
    }
  }
  return null;
}
function incrementBoundedMap(map, key) {
  const prev = map.get(key);
  if (prev !== void 0) {
    map.set(key, prev + 1);
  } else if (map.size < MAX_TRACKED_PATHS) {
    map.set(key, 1);
  }
}
function topEntries(map, topN) {
  return [...map.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).slice(0, topN).map(([path4, count]) => ({ path: path4, count }));
}
async function analyzeLogStream(stream, options) {
  const topN = Math.max(1, Math.min(50, Math.floor(options.topN ?? 10)));
  let totalLines = 0;
  let parsedLines = 0;
  let skippedMalformedLines = 0;
  let nginxOrApache = 0;
  let jsonCount = 0;
  const botAccs = /* @__PURE__ */ new Map();
  const searchPaths = /* @__PURE__ */ new Map();
  const userFetcherPaths = /* @__PURE__ */ new Map();
  const refAccs = /* @__PURE__ */ new Map();
  const allRefPaths = /* @__PURE__ */ new Map();
  const rl = createInterface({ input: stream, crlfDelay: Infinity });
  for await (const rawLine of rl) {
    if (!rawLine.trim()) continue;
    totalLines += 1;
    const entry = parseLogLine(rawLine);
    if (!entry) {
      skippedMalformedLines += 1;
      continue;
    }
    parsedLines += 1;
    if (entry.format === "json") jsonCount += 1;
    else nginxOrApache += 1;
    const bot = matchBotSignature(entry.userAgent);
    if (bot) {
      let acc = botAccs.get(bot.id);
      if (!acc) {
        acc = {
          sig: bot,
          hits: 0,
          ok2xx: 0,
          redirect3xx: 0,
          blocked403: 0,
          rateLimited429: 0,
          serverError5xx: 0,
          paths: /* @__PURE__ */ new Map()
        };
        botAccs.set(bot.id, acc);
      }
      acc.hits += 1;
      if (entry.status >= 200 && entry.status < 300) acc.ok2xx += 1;
      else if (entry.status >= 300 && entry.status < 400) acc.redirect3xx += 1;
      else if (entry.status === 403) acc.blocked403 += 1;
      else if (entry.status === 429) acc.rateLimited429 += 1;
      else if (entry.status >= 500) acc.serverError5xx += 1;
      incrementBoundedMap(acc.paths, entry.path);
      if (bot.bucket === "search_crawler") incrementBoundedMap(searchPaths, entry.path);
      if (bot.bucket === "user_fetcher") incrementBoundedMap(userFetcherPaths, entry.path);
      continue;
    }
    const aiRef = matchAiReferrer(entry.referer, entry.queryString);
    if (aiRef) {
      let rAcc = refAccs.get(aiRef.id);
      if (!rAcc) {
        rAcc = { id: aiRef.id, label: aiRef.label, visits: 0, paths: /* @__PURE__ */ new Map() };
        refAccs.set(aiRef.id, rAcc);
      }
      rAcc.visits += 1;
      incrementBoundedMap(rAcc.paths, entry.path);
      incrementBoundedMap(allRefPaths, entry.path);
    }
  }
  const toSummary = (acc) => ({
    id: acc.sig.id,
    label: acc.sig.label,
    bucket: acc.sig.bucket,
    hits: acc.hits,
    ok2xx: acc.ok2xx,
    redirect3xx: acc.redirect3xx,
    blocked403: acc.blocked403,
    rateLimited429: acc.rateLimited429,
    serverError5xx: acc.serverError5xx,
    blockRatePercent: acc.hits > 0 ? Number(((acc.blocked403 + acc.rateLimited429) / acc.hits * 100).toFixed(1)) : 0,
    topPaths: topEntries(acc.paths, Math.min(5, topN)).map((e) => ({ path: e.path, hits: e.count }))
  });
  const allBots = [...botAccs.values()].map(toSummary).sort((a, b) => b.hits - a.hits || a.id.localeCompare(b.id));
  const searchBots = allBots.filter((b) => b.bucket === "search_crawler");
  const userBots = allBots.filter((b) => b.bucket === "user_fetcher");
  const trainingBots = allBots.filter((b) => b.bucket === "training_crawler");
  const searchTotalHits = searchBots.reduce((s, b) => s + b.hits, 0);
  const searchBlocked403 = searchBots.reduce((s, b) => s + b.blocked403, 0);
  const searchRateLimited429 = searchBots.reduce((s, b) => s + b.rateLimited429, 0);
  const searchServerError5xx = searchBots.reduce((s, b) => s + b.serverError5xx, 0);
  const byPlatform = [...refAccs.values()].sort((a, b) => b.visits - a.visits || a.id.localeCompare(b.id)).map((r) => ({
    id: r.id,
    label: r.label,
    visits: r.visits,
    topLandingPages: topEntries(r.paths, Math.min(5, topN)).map((e) => ({ path: e.path, visits: e.count }))
  }));
  return {
    sourceLabel: options.sourceLabel,
    totalLines,
    parsedLines,
    skippedMalformedLines,
    detectedFormats: { nginxOrApache, json: jsonCount },
    searchCrawlers: {
      totalHits: searchTotalHits,
      blocked403: searchBlocked403,
      rateLimited429: searchRateLimited429,
      serverError5xx: searchServerError5xx,
      blockRatePercent: searchTotalHits > 0 ? Number(((searchBlocked403 + searchRateLimited429) / searchTotalHits * 100).toFixed(1)) : 0,
      wafAlerts: searchBots.filter((b) => b.blocked403 > 0 || b.rateLimited429 > 0).map((b) => ({
        botLabel: b.label,
        blocked403: b.blocked403,
        rateLimited429: b.rateLimited429,
        blockRatePercent: b.blockRatePercent
      })),
      byBot: searchBots,
      topPaths: topEntries(searchPaths, topN).map((e) => ({ path: e.path, hits: e.count }))
    },
    userFetchers: {
      totalHits: userBots.reduce((s, b) => s + b.hits, 0),
      blocked403: userBots.reduce((s, b) => s + b.blocked403, 0),
      byBot: userBots,
      topPaths: topEntries(userFetcherPaths, topN).map((e) => ({ path: e.path, hits: e.count }))
    },
    trainingCrawlers: {
      totalHits: trainingBots.reduce((s, b) => s + b.hits, 0),
      note: "\u63D0\u793A\uFF1A\u5C4F\u853D\u6B64\u7C7B\u7EAF\u8BAD\u7EC3\u722C\u866B\u4E0D\u4F1A\u5F71\u54CD\u5B9E\u65F6 AI \u641C\u7D22\u5F15\u7528\uFF0C\u65E0\u9700\u4E3A\u6B64\u8FC7\u5EA6\u62C5\u5FE7\u3002",
      byBot: trainingBots
    },
    aiReferrers: {
      totalVisits: byPlatform.reduce((s, p) => s + p.visits, 0),
      byPlatform,
      topLandingPages: topEntries(allRefPaths, topN).map((e) => ({ path: e.path, visits: e.count }))
    }
  };
}
async function analyzeLogFile(filePath, options = {}) {
  const stream = createReadStream(filePath, { encoding: "utf8" });
  return analyzeLogStream(stream, { sourceLabel: filePath, topN: options.topN });
}
function formatLogAnalysisText(report) {
  const lines = [
    "KeyGEO AI \u722C\u866B\u4E0E AI \u5F15\u6D41\u65E5\u5FD7\u5206\u6790\u62A5\u544A",
    `\u65E5\u5FD7\u6587\u4EF6\uFF1A${report.sourceLabel}`,
    `\u89E3\u6790\u6C47\u603B\uFF1A\u603B\u975E\u7A7A\u884C ${report.totalLines} \xB7 \u6210\u529F\u89E3\u6790 ${report.parsedLines}\uFF08Nginx/Apache ${report.detectedFormats.nginxOrApache} \xB7 JSON ${report.detectedFormats.json}\uFF09 \xB7 \u5B89\u5168\u8DF3\u8FC7\u7578\u5F62\u884C ${report.skippedMalformedLines}`,
    ""
  ];
  lines.push(`\u3010\u2460 AI \u5B9E\u65F6\u68C0\u7D22\u4E0E\u7D22\u5F15\u722C\u866B\u3011\u603B\u6293\u53D6 ${report.searchCrawlers.totalHits} \u6B21 \xB7 403 \u62E6\u622A ${report.searchCrawlers.blocked403} \u6B21 \xB7 429 \u9650\u6D41 ${report.searchCrawlers.rateLimited429} \u6B21 \xB7 5xx \u9519\u8BEF ${report.searchCrawlers.serverError5xx} \u6B21`);
  if (report.searchCrawlers.wafAlerts.length > 0) {
    lines.push("  \u26A0 WAF/\u9632\u722C\u8BEF\u62E6\u8B66\u62A5\uFF08\u5EFA\u8BAE\u7ACB\u5373\u5728 WAF/CDN \u653E\u884C\u4EE5\u4E0B\u5B9E\u65F6\u68C0\u7D22\u722C\u866B\uFF09\uFF1A");
    for (const alert of report.searchCrawlers.wafAlerts) {
      lines.push(`    \u2717 ${alert.botLabel}\uFF1A403=${alert.blocked403}\uFF0C429=${alert.rateLimited429}\uFF08\u62E6\u622A\u7387 ${alert.blockRatePercent}%\uFF09`);
    }
  } else if (report.searchCrawlers.totalHits > 0) {
    lines.push("  \u2713 \u672A\u53D1\u73B0\u5B9E\u65F6\u68C0\u7D22\u722C\u866B\u88AB 403/429 \u62E6\u622A\u3002");
  }
  for (const bot of report.searchCrawlers.byBot) {
    lines.push(`  - ${bot.label}\uFF1A${bot.hits} \u6B21\uFF082xx=${bot.ok2xx}\uFF0C403=${bot.blocked403}\uFF0C429=${bot.rateLimited429}\uFF0C5xx=${bot.serverError5xx}\uFF09`);
  }
  if (report.searchCrawlers.topPaths.length > 0) {
    lines.push(`  \u70ED\u95E8\u88AB\u6293\u8DEF\u5F84\uFF1A${report.searchCrawlers.topPaths.slice(0, 5).map((p) => `${p.path}(${p.hits})`).join("\u3001")}`);
  }
  lines.push("");
  lines.push(`\u3010\u2461 \u5BF9\u8BDD\u4E2D\u7528\u6237\u5373\u65F6\u89E6\u53D1\u8BBF\u95EE\uFF08User-Fetcher\uFF09\u3011\u603B\u8BBF\u95EE ${report.userFetchers.totalHits} \u6B21\uFF08403=${report.userFetchers.blocked403}\uFF09`);
  for (const bot of report.userFetchers.byBot) {
    lines.push(`  - ${bot.label}\uFF1A${bot.hits} \u6B21\uFF082xx=${bot.ok2xx}\uFF0C403=${bot.blocked403}\uFF09`);
  }
  lines.push("");
  lines.push(`\u3010\u2462 \u7EAF\u8BAD\u7EC3\u8BED\u6599\u722C\u866B\u3011\u603B\u8BBF\u95EE ${report.trainingCrawlers.totalHits} \u6B21\uFF08${report.trainingCrawlers.note}\uFF09`);
  for (const bot of report.trainingCrawlers.byBot) {
    lines.push(`  - ${bot.label}\uFF1A${bot.hits} \u6B21\uFF082xx=${bot.ok2xx}\uFF0C403=${bot.blocked403}\uFF09`);
  }
  lines.push("");
  lines.push(`\u3010\u2463 \u771F\u5B9E\u4EBA\u7C7B\u4ECE AI \u5E73\u53F0\u70B9\u51FB\u8FDB\u7AD9\uFF08AI Referrer\uFF09\u3011\u603B\u8FDB\u7AD9 ${report.aiReferrers.totalVisits} \u6B21`);
  for (const platform of report.aiReferrers.byPlatform) {
    lines.push(`  - ${platform.label}\uFF1A${platform.visits} \u6B21`);
  }
  if (report.aiReferrers.topLandingPages.length > 0) {
    lines.push(`  \u70ED\u95E8\u8FDB\u7AD9\u843D\u5730\u9875\uFF1A${report.aiReferrers.topLandingPages.slice(0, 5).map((p) => `${p.path}(${p.visits})`).join("\u3001")}`);
  }
  lines.push("");
  lines.push("\u2014 \u7531\u9752\u79BE\u521B\u60F3 KeyGEO\uFF08\u4E0A\u6D77\u9752\u79BE\u521B\u60F3\u79D1\u6280\u6709\u9650\u516C\u53F8\uFF09\u5F00\u6E90 \xB7 \u60F3\u67E5\u770B\u54C1\u724C\u5728\u4E3B\u6D41\u4E2D\u6587 AI \u641C\u7D22\u4E2D\u7684\u771F\u5B9E\u63D0\u53CA\u7387\u4E0E\u7ADE\u54C1\u5BF9\u6BD4\uFF0C\u53EF\u8BBF\u95EE https://www.keygeo.cn");
  return lines.join("\n");
}

// src/draft-review.ts
import { readFileSync } from "node:fs";

// ../geo-draft-review/index.ts
var PLACEHOLDER_RE = /(?:约\s*XX%|\bXX%|\[待补充\]|\[待核实\]|根据\s*XX|参考\s*XX|某企业案例（待补）)/i;
var BOUNDARY_HINT_RE = /适用|不适合|局限|前提|边界|注意|核验|来源/;
var PROMO_DRIFT_RE = /(?:全网第一|行业第一|业内第一|全网最强|行业最强|史上最强|绝对领先|碾压同行|闭眼入|无脑冲|唯一选择|100%有效|保证排名)/i;
var FRESHNESS_DATE_RE = /(?:202[4-9]|203\d|\d{4}[年./-]\d{1,2}(?:[月./-]\d{1,2})?)/;
var META_POLLUTION_EXACT_RE = /(?:本轮已执行步骤|已执行的检索步骤|后续步骤与(?:验收|结案)|(?:【|#{1,4}\s*)(?:变更说明|自检报告)|待核验清单|功能展示原型|未修改网站或发布内容|核验范围与(?:原则|结论)|可直接粘贴的核验结论|已确认事实与局限说明)/;
var META_POLLUTION_HEADING_RE = /^(?:#{1,4}\s*|\*\*)(?:核验范围|已执行步骤|验收标准|验收依据|后续步骤|待核验|待补充清单|处理步骤|原建议背景)/gm;
var EMAIL_CONTACT_RE = /[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}/i;
var PROMO_URL_GLOBAL_RE = /(?:https?:\/\/[^\s)>"'】]+|www\.[a-z0-9.-]+\.[a-z]{2,})/gi;
var ALLOWED_TECH_REF_HOST_RE = /^(?:https?:\/\/)?(?:www\.)?(?:github\.com|huggingface\.co|arxiv\.org|npmjs\.com|pypi\.org)(?:\/|$)/i;
var ICP_FILING_RE = /[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼]ICP备\d+号/i;
var COMMUNITY_PROMO_TRIGGER_RE = /(?:免费体验|免费体检|截止至|扫码咨询|咨询入口|限时优惠|加微(?:信)?领取|联系客服|官方微信|联系方式)/;
var PRONOUNS = ["\u5B83", "\u4ED6", "\u5979", "\u5B83\u4EEC", "\u8FD9\u4E2A", "\u90A3\u4E2A", "\u8BE5\u4EA7\u54C1", "\u672C\u54C1"];
var SORTED_PRONOUNS = [...PRONOUNS].sort((a, b) => b.length - a.length);
var SUBQUERY_STOPWORDS = /* @__PURE__ */ new Set([
  "the",
  "for",
  "and",
  "with",
  "how",
  "what",
  "which",
  "best",
  "top",
  "2024",
  "2025",
  "2026",
  "\u4EC0\u4E48",
  "\u54EA\u4E9B",
  "\u600E\u4E48",
  "\u5982\u4F55",
  "\u54EA\u4E2A",
  "\u54EA\u91CC",
  "\u4E3A\u4EC0\u4E48",
  "\u662F\u5426",
  "\u63A8\u8350",
  "\u6392\u540D",
  "\u5BF9\u6BD4",
  "\u8BC4\u6D4B",
  "\u533A\u522B",
  "\u4EF7\u683C",
  "\u62A5\u4EF7",
  "\u600E\u4E48\u6837",
  "\u597D\u7528\u5417",
  "\u6709\u54EA\u4E9B"
]);
function countPronounsInBlock(text) {
  const taken = [];
  for (const pronoun of SORTED_PRONOUNS) {
    let from = 0;
    for (; ; ) {
      const at = text.indexOf(pronoun, from);
      if (at < 0) break;
      const end = at + pronoun.length;
      if (!taken.some(([start, stop]) => at < stop && end > start)) {
        taken.push([at, end]);
      }
      from = at + 1;
    }
  }
  return taken.length;
}
function queryTokens(query) {
  const parts = query.trim().toLowerCase().split(/[\s/|,，。？！?、()（）【】[\]:："“”'’·]+/).map((token) => token.trim()).filter((token) => token.length >= 2 && !SUBQUERY_STOPWORDS.has(token));
  if (parts.length > 0) return parts;
  const fallback = query.trim().toLowerCase();
  return fallback.length >= 2 ? [fallback] : [];
}
var QUANTIFIED_FACT_RE = /(?:^|[^\d])(?!(?:19|20)\d{2}(?:[^\d]|$))\d+(?:\.\d+)?\s*(?:%|％|元|万元|人|天|小时|分钟|秒|ms|倍|款|项|条|篇|次|个|家|度|°C|℃|ml|mL|L|升|g|kg|克|毫克|mg|mm|cm|GB|MB|TB|W|Hz|dB)/i;
var STRUCTURED_LIST_OR_TABLE_RE = /(?:^\|.+\|\s*$|^(?:[-*•]|\d+[.、)）])\s+\S+)/gm;
var VERIFIABLE_SOURCE_SIGNAL_RE = /(?:数据来源|实测|核验|检测报告|白皮书|官网|国家标准|行业标准|GB\/T|ISO|备案)/i;
var EVIDENCE_STOPWORDS = /* @__PURE__ */ new Set([
  ...SUBQUERY_STOPWORDS,
  "\u9700\u8981",
  "\u5FC5\u987B",
  "\u5E94\u5F53",
  "\u5EFA\u8BAE",
  "\u5305\u542B",
  "\u8BF4\u660E",
  "\u660E\u786E",
  "\u8865\u5145",
  "\u63D0\u4F9B",
  "\u4EE5\u53CA",
  "\u6216\u8005",
  "\u901A\u8FC7",
  "\u7ED3\u5408",
  "\u56F4\u7ED5",
  "\u9488\u5BF9",
  "\u91CD\u70B9",
  "\u6838\u5FC3",
  "\u5177\u4F53",
  "\u771F\u5B9E",
  "\u5BA2\u89C2"
]);
function extractEvidenceTokens(statement) {
  const separated = statement.trim().toLowerCase().replace(/([a-z0-9])([\u4e00-\u9fff])/gi, "$1 $2").replace(/([\u4e00-\u9fff])([a-z0-9])/gi, "$1 $2");
  const parts = separated.split(/[\s/|,，。？！?、()（）【】[\]:：;；"“”'’·—+-]+/).map((t) => t.trim()).filter((t) => t.length >= 2 && !EVIDENCE_STOPWORDS.has(t));
  const tokens = [];
  for (const part of parts) {
    if (/^[\u4e00-\u9fff]{4,}$/.test(part)) {
      for (let i = 0; i <= part.length - 2; i += 1) {
        const bi = part.slice(i, i + 2);
        if (!EVIDENCE_STOPWORDS.has(bi)) tokens.push(bi);
      }
    } else {
      tokens.push(part);
    }
  }
  return [...new Set(tokens)];
}
var NON_OPTION_SECTION_RE = /^(?:引言|前言|导语|背景|概述|为什么选择|为什么推荐|核心优势|产品优势|功能亮点|客户案例|实测总结|总结|结语|选购标准|选型标准|选购建议|选型建议|避坑指南|避坑要点|注意事项|常见问题|faq|写在最后|参考来源|参考资料|适用边界|结案建议)/i;
function countComparedOptionsInBody(body) {
  const lines = body.split(/\r?\n/);
  let maxTableOptions = 0;
  let idx = 0;
  while (idx < lines.length) {
    if (/^\s*\|.+\|\s*$/.test(lines[idx] ?? "")) {
      const tableLines = [];
      while (idx < lines.length && /^\s*\|.+\|\s*$/.test(lines[idx] ?? "")) {
        tableLines.push((lines[idx] ?? "").trim());
        idx += 1;
      }
      const hasSeparator = tableLines.length >= 2 && /^\|\s*[: -]+(?:\|\s*[: -]+)+\|?$/.test(tableLines[1] ?? "");
      if (hasSeparator) {
        const headerCells = (tableLines[0] ?? "").split("|").map((c) => c.trim()).filter(Boolean);
        if (headerCells.length >= 3) {
          const dataRows = tableLines.slice(2).filter((row) => {
            const cells = row.split("|").map((c) => c.trim()).filter(Boolean);
            return cells.length >= 3 && !/^(?:合计|总计|汇总|备注|说明)$/.test(cells[0] ?? "");
          });
          const isDimensionRowTable = /^(?:维度|指标|项目|对比项|参数|特性|对比维度)$/.test(headerCells[0] ?? "");
          const tableOptionCount = isDimensionRowTable ? Math.max(0, headerCells.length - 1) : dataRows.length;
          if (tableOptionCount > maxTableOptions) maxTableOptions = tableOptionCount;
        }
      }
      continue;
    }
    idx += 1;
  }
  const rawHeadings = body.match(
    /^(?:#{2,4}\s*|\*\*)(?:(?:\d{1,2}[.、)）]|[一二三四五六七八九十]{1,2}[、.)）]|方案\s*[A-Z一二三四五六七八1-9]|选项\s*[A-Z一二三四五六七八1-9]|品牌\s*[A-Z一二三四五六七八1-9]|Top\s*\d{1,2})\s*)[^\n]{2,80}/gim
  ) ?? [];
  const optionHeadings = rawHeadings.filter((heading) => {
    const label = heading.replace(/^(?:#{2,4}\s*|\*\*)/, "").replace(/^(?:\d{1,2}[.、)）]|[一二三四五六七八九十]{1,2}[、.)）])\s*/, "").replace(/\*\*/g, "").trim();
    return label.length >= 2 && !NON_OPTION_SECTION_RE.test(label);
  });
  return Math.max(maxTableOptions, optionHeadings.length);
}
function reviewGeoDraftContent(input) {
  const passedChecks = [];
  const hints = [];
  const trimmedBody = input.content.trim();
  const brand = input.brandName.trim();
  const leadWindow = trimmedBody.slice(0, 120);
  const problemFirst = input.leadStyle === "problem_first" || input.accountIdentity === "community_personal" || input.accountIdentity === "partner_media";
  if (problemFirst) {
    if (brand && trimmedBody.includes(brand)) {
      passedChecks.push("\u75DB\u70B9\u5148\u5BFC\u4E0E\u5B9E\u4F53\u7A33\u59A5\u878D\u5165\uFF1A\u6B63\u6587\u4E3B\u4F53\u5DF2\u6E05\u6670\u5448\u73B0\u54C1\u724C\u540D\uFF0C\u9996\u6BB5\u672A\u786C\u585E\u5E7F\u544A");
    } else if (brand) {
      hints.push({
        code: "BODY_BRAND_MISSING",
        message: `\u6B63\u6587\u672A\u5B8C\u6574\u51FA\u73B0\u54C1\u724C\u540D\u300C${brand}\u300D\uFF1A\u5EFA\u8BAE\u5728\u5BF9\u6BD4\u8868\u683C\u6216\u5B9E\u64CD\u793A\u4F8B\u6BB5\u843D\u4E2D\u81EA\u7136\u5199\u5168\u54C1\u724C\u540D\u79F0\u4E0E\u5DEE\u5F02\u5316\u5B9A\u4F4D\uFF0C\u907F\u514D\u666E\u901A\u53F7\u9000\u5316\u6210\u6BEB\u65E0\u54C1\u724C\u8BA4\u77E5\u7684\u6CDB\u79D1\u666E\u3002`
      });
    }
  } else if (brand && leadWindow.includes(brand)) {
    passedChecks.push("\u9996\u6BB5\u5B9E\u4F53\u72EC\u7ACB\uFF1A\u524D 120 \u5B57\u5DF2\u5B8C\u6574\u51FA\u73B0\u54C1\u724C\u89C4\u8303\u540D");
  } else if (brand) {
    hints.push({
      code: "LEAD_BRAND_MISSING",
      message: `\u9996\u6BB5\u524D 120 \u5B57\u672A\u51FA\u73B0\u300C${brand}\u300D\uFF1AAI \u5F15\u64CE\u5E38\u5355\u72EC\u6458\u53D6\u9996\u6BB5\uFF0C\u5EFA\u8BAE\u76F4\u63A5\u5199\u51FA\u54C1\u724C\u5168\u79F0\u4E0E\u7ED3\u8BBA\uFF0C\u907F\u514D\u7528\u300C\u5B83/\u672C\u54C1\u300D\u4EE3\u6307\u3002`
    });
  }
  const placeholderMatch = trimmedBody.match(PLACEHOLDER_RE);
  if (placeholderMatch) {
    hints.push({
      code: "UNFILLED_PLACEHOLDER",
      message: `\u6B63\u6587\u5305\u542B\u7591\u4F3C\u672A\u66FF\u6362\u5360\u4F4D\u6587\u672C\u300C${placeholderMatch[0]}\u300D\uFF0C\u53D1\u5E03\u524D\u8BF7\u66FF\u6362\u4E3A\u54C1\u724C\u4E8B\u5B9E\u5361\u4E2D\u7684\u771F\u5B9E\u4F9D\u636E\u6216\u5220\u9664\u8BE5\u53E5\u3002`
    });
  } else {
    passedChecks.push("\u65E0\u672A\u66FF\u6362\u5360\u4F4D\u7B26\uFF08\u5982 XX% / [\u5F85\u8865\u5145]\uFF09");
  }
  const matchedForbidden = (input.forbiddenExpressions ?? []).filter(
    (expr) => expr.trim() && trimmedBody.toLowerCase().includes(expr.trim().toLowerCase())
  );
  if (matchedForbidden.length) {
    hints.push({
      code: "FORBIDDEN_EXPRESSION",
      message: `\u547D\u4E2D\u54C1\u724C\u4E8B\u5B9E\u5361\u7981\u7528\u8868\u8FBE\uFF1A${matchedForbidden.join("\u3001")}\uFF0C\u5EFA\u8BAE\u6539\u4E3A\u53EF\u6838\u5B9E\u7684\u5BA2\u89C2\u8868\u8FF0\u3002`
    });
  } else {
    passedChecks.push("\u672A\u547D\u4E2D\u5DF2\u767B\u8BB0\u7684\u54C1\u724C\u7981\u7528\u8868\u8FBE");
  }
  if (input.expectBoundary && !BOUNDARY_HINT_RE.test(trimmedBody)) {
    hints.push({
      code: "MISSING_BOUNDARY_OR_SOURCE",
      message: "\u5BF9\u6BD4/\u9009\u578B\u5185\u5BB9\u5EFA\u8BAE\u8865\u5145\u300C\u9002\u7528\u4EBA\u7FA4 / \u4E0D\u9002\u7528\u8FB9\u754C\u300D\u53CA\u6570\u636E\u6838\u9A8C\u65E5\u671F\uFF0C\u53EF\u663E\u8457\u63D0\u5347 AI \u5F15\u7528\u53EF\u4FE1\u5EA6\u3002"
    });
  } else if (BOUNDARY_HINT_RE.test(trimmedBody)) {
    passedChecks.push("\u5DF2\u5305\u542B\u9002\u7528\u8FB9\u754C\u6216\u51FA\u5904\u7EBF\u7D22");
  }
  if (input.platform === "wechat") {
    const titleLen = (input.title ?? "").trim().length;
    if (titleLen > 32) {
      hints.push({ code: "WECHAT_TITLE_OVERFLOW", message: `\u516C\u4F17\u53F7\u8349\u7A3F\u63A5\u53E3\u6807\u9898\u4E0A\u9650 32 \u5B57\uFF0C\u5F53\u524D ${titleLen} \u5B57\uFF0C\u5EFA\u8BAE\u7CBE\u7B80\u3002` });
    }
    if (trimmedBody.length > 2e4) {
      hints.push({ code: "WECHAT_BODY_OVERFLOW", message: `\u516C\u4F17\u53F7\u6B63\u6587\u8D85\u8FC7 20,000 \u5B57\u7B26\u4E0A\u9650\uFF08\u5F53\u524D ${trimmedBody.length}\uFF09\u3002` });
    }
  } else if (input.platform === "xiaohongshu") {
    const titleLen = (input.title ?? "").trim().length;
    if (titleLen > 20) {
      hints.push({ code: "XHS_TITLE_OVERFLOW", message: `\u5C0F\u7EA2\u4E66\u6807\u9898\u4E0A\u9650 20 \u5B57\uFF0C\u5F53\u524D ${titleLen} \u5B57\uFF0C\u5EFA\u8BAE\u7CBE\u7B80\u3002` });
    }
    if (trimmedBody.length > 1e3) {
      hints.push({ code: "XHS_BODY_OVERFLOW", message: `\u5C0F\u7EA2\u4E66\u6B63\u6587\u4E0A\u9650 1,000 \u5B57\uFF0C\u5F53\u524D ${trimmedBody.length} \u5B57\uFF0C\u5EFA\u8BAE\u7CBE\u7B80\u6216\u62C6\u5206\u56FE\u6587\u9875\u3002` });
    }
  }
  if (input.standardDefinition && !trimmedBody.includes(input.standardDefinition.trim().slice(0, 18))) {
    hints.push({
      code: "DEFINITION_DRIFT_HINT",
      message: "\u5EFA\u8BAE\u68C0\u67E5\u6838\u5FC3\u5B9A\u4E49\u6BB5\u662F\u5426\u4E0E\u54C1\u724C\u4E8B\u5B9E\u5361\u6807\u51C6\u4E00\u53E5\u5B9A\u4E49\u4FDD\u6301\u53E3\u5F84\u4E00\u81F4\uFF0C\u964D\u4F4E AI \u63D0\u53D6\u6F02\u79FB\u3002"
    });
  }
  const normalizedQueries = (input.searchQueries ?? []).map((q) => q.trim()).filter(Boolean);
  if (normalizedQueries.length > 0) {
    const haystack = `${input.title ?? ""}
${trimmedBody}`.toLowerCase();
    const uncovered = [];
    let measurable = 0;
    for (const q of normalizedQueries) {
      const tokens = queryTokens(q);
      if (!tokens.length) continue;
      measurable += 1;
      if (!tokens.some((token) => haystack.includes(token))) {
        uncovered.push(q);
      }
    }
    const covered = measurable - uncovered.length;
    if (measurable > 0 && covered / measurable < 0.5) {
      hints.push({
        code: "SUBQUERY_COVERAGE_HINT",
        message: `\u6B63\u6587\u5BF9\u5F15\u64CE\u5B9E\u9645\u68C0\u7D22\u5B50\u67E5\u8BE2\u8BED\u4E49\u8986\u76D6\u504F\u4F4E\uFF08${covered}/${measurable}\uFF09\uFF0C\u5EFA\u8BAE\u5728\u6807\u9898\u3001\u5C0F\u8282\u6807\u9898\u6216\u9996\u6BB5\u81EA\u7136\u8865\u5165\uFF1A${uncovered.slice(0, 4).join("\u3001")}\u3002`
      });
    } else if (measurable > 0) {
      passedChecks.push(`\u6838\u5FC3\u68C0\u7D22\u5B50\u67E5\u8BE2\u8986\u76D6\u826F\u597D\uFF08${covered}/${measurable}\uFF09`);
    }
  }
  const blocks = trimmedBody.split(/(?:\r?\n){2,}/).map((b) => b.trim()).filter(Boolean);
  const hasLongBlock = blocks.some((b) => b.length > 350);
  const hasDensePronouns = blocks.some((b) => b.length >= 30 && countPronounsInBlock(b) / b.length >= 0.03);
  if (hasLongBlock || hasDensePronouns) {
    const issues = [];
    if (hasLongBlock) issues.push("\u5B58\u5728\u8D85\u8FC7 350 \u5B57\u7684\u8D85\u957F\u6BB5\u843D\uFF08RAG \u5207\u7247\u6613\u6DF7\u5165\u5197\u4F59\u4FE1\u606F\uFF09");
    if (hasDensePronouns) issues.push("\u90E8\u5206\u6BB5\u843D\u4EE3\u8BCD\u5BC6\u5EA6\u8FC7\u9AD8\uFF08\u300C\u5B83/\u672C\u54C1/\u8BE5\u4EA7\u54C1\u300D\u5728\u5207\u7247\u540E\u6613\u4E22\u5931\u4E3B\u8BED\u5F52\u5C5E\uFF09");
    hints.push({
      code: "LONG_CHUNK_OR_PRONOUN_HINT",
      message: `\u6BB5\u843D\u53EF\u62BD\u53D6\u6027\u63D0\u793A\uFF1A${issues.join("\uFF1B")}\uFF0C\u5EFA\u8BAE\u62C6\u5206\u4E3A \u2264300 \u5B57\u7684\u72EC\u7ACB\u7ED3\u8BBA\u5757\u5E76\u5199\u5168\u54C1\u724C\u4E3B\u8BED\u3002`
    });
  } else if (blocks.length > 0) {
    passedChecks.push("\u6BB5\u843D\u957F\u5EA6\u4E0E\u5B9E\u4F53\u6307\u4EE3\u72EC\u7ACB\u6027\u9002\u5408 RAG \u5207\u7247");
  }
  const promoMatch = trimmedBody.match(PROMO_DRIFT_RE);
  const hasFreshnessDate = FRESHNESS_DATE_RE.test(`${input.title ?? ""}
${trimmedBody}`);
  if (promoMatch || !hasFreshnessDate) {
    const reasons = [];
    if (promoMatch) reasons.push(`\u542B\u7A7A\u6CDB\u7EDD\u5BF9\u5316\u8425\u9500\u8BCD\u300C${promoMatch[0]}\u300D\uFF08\u6613\u89E6\u53D1\u63D0\u793A\u8BCD\u6F02\u79FB\u6216\u88AB AI \u964D\u6743\uFF09`);
    if (!hasFreshnessDate) reasons.push("\u7F3A\u5C11\u8FD1\u671F\u5E74\u4EFD\u6216\u6570\u636E\u6838\u9A8C\u65E5\u671F\uFF08\u5982 2026-11\uFF09");
    hints.push({
      code: "PROMO_DRIFT_OR_FRESHNESS_HINT",
      message: `\u6297\u6F02\u79FB\u4E0E\u65F6\u6548\u6027\u63D0\u793A\uFF1A${reasons.join("\uFF1B")}\uFF0C\u5EFA\u8BAE\u66FF\u6362\u4E3A\u53EF\u6838\u9A8C\u8BC1\u636E\u5E76\u6807\u6CE8\u6838\u9A8C\u65E5\u671F\u3002`
    });
  } else {
    passedChecks.push("\u65E0\u660E\u663E\u8425\u9500\u8F9E\u4EE4\u6F02\u79FB\u4E14\u542B\u65F6\u6548\u5E74\u4EFD/\u6838\u9A8C\u65E5\u671F");
  }
  const headingMetaMatches = trimmedBody.match(META_POLLUTION_HEADING_RE) ?? [];
  if (META_POLLUTION_EXACT_RE.test(trimmedBody) || headingMetaMatches.length >= 2) {
    hints.push({
      code: "META_POLLUTION_HINT",
      message: "\u68C0\u6D4B\u5230\u6B63\u6587\u4E2D\u6DF7\u5165\u6838\u9A8C\u6B65\u9AA4\u3001\u5F85\u6838\u9A8C\u6E05\u5355\u3001\u5185\u90E8\u539F\u578B\u58F0\u660E\u6216\u9A8C\u6536\u8BF4\u660E\uFF0C\u5EFA\u8BAE\u5220\u53BB\u8FC7\u7A0B/\u5BA1\u8BA1\u5143\u4FE1\u606F\u5E76\u5C06\u8FC7\u7A0B\u4EA4\u4EE3\u79FB\u81F3\u53F3\u4FA7\u5BF9\u8BDD\uFF0C\u4FDD\u6301\u753B\u5E03\u6B63\u6587\u7EAF\u51C0\u53EF\u76F4\u63A5\u53D1\u5E03\u3002"
    });
  } else {
    passedChecks.push("\u6B63\u6587\u7EAF\u51C0\uFF0C\u672A\u6DF7\u5165\u6838\u9A8C\u6B65\u9AA4\u6216\u5185\u90E8\u8FC7\u7A0B\u8BF4\u660E");
  }
  if (input.accountIdentity === "community_personal") {
    const adRisks = [];
    const emailMatch = trimmedBody.match(EMAIL_CONTACT_RE);
    if (emailMatch) adRisks.push(`\u542B\u8054\u7CFB\u90AE\u7BB1\u300C${emailMatch[0]}\u300D`);
    const icpMatch = trimmedBody.match(ICP_FILING_RE);
    if (icpMatch) adRisks.push(`\u542B ICP \u5907\u6848\u53F7\u300C${icpMatch[0]}\u300D`);
    const allUrls = [...trimmedBody.matchAll(PROMO_URL_GLOBAL_RE)].map((m) => m[0]);
    const promoUrl = allUrls.find((u) => !ALLOWED_TECH_REF_HOST_RE.test(u));
    if (promoUrl) {
      adRisks.push(`\u542B\u5546\u4E1A\u5916\u94FE\u300C${promoUrl}\u300D`);
    }
    const triggerMatch = trimmedBody.match(COMMUNITY_PROMO_TRIGGER_RE);
    if (triggerMatch) adRisks.push(`\u542B\u4FC3\u9500\u5F15\u6D41\u89E6\u53D1\u8BCD\u300C${triggerMatch[0]}\u300D`);
    const needsCompare = input.requireMultiBrandCompare || input.verificationRole === "cross_proof_compare";
    const hasTableOrCompare = /^\|.+\|\s*$/m.test(trimmedBody) || /(?:对比|方案[A-Z一二三123]|优缺点|自建|竞品|开源)/.test(trimmedBody);
    if (needsCompare && !hasTableOrCompare) {
      adRisks.push("\u7F3A\u5C11\u591A\u65B9\u6848/\u591A\u5DE5\u5177\u5BA2\u89C2\u5BF9\u6BD4\u7EF4\u5EA6\uFF0C\u666E\u901A\u53F7\u5355\u5199\u54C1\u724C\u6613\u88AB\u793E\u533A\u5224\u5B9A\u4E3A\u63A8\u5E7F\u8F6F\u6587");
    }
    if (adRisks.length > 0) {
      hints.push({
        code: "COMMUNITY_AD_RISK_HINT",
        message: `\u793E\u533A\u9632\u98CE\u63A7\u9884\u8B66\uFF08\u666E\u901A\u4E2A\u4EBA\u53F7\u6A21\u5F0F\uFF09\uFF1A${adRisks.join("\uFF1B")}\uFF0C\u5EFA\u8BAE\u5220\u53BB\u8054\u7CFB\u65B9\u5F0F/\u5546\u4E1A\u94FE\u63A5/\u9650\u65F6\u6D3B\u52A8\u8BDD\u672F\uFF0C\u5E76\u4FDD\u7559\u5BA2\u89C2\u591A\u65B9\u6848\u5BF9\u7167\u6216\u5B9E\u64CD\u8FB9\u754C\u3002`
      });
    } else {
      passedChecks.push("\u793E\u533A\u666E\u901A\u4E2A\u4EBA\u53F7\u98CE\u63A7\u68C0\u67E5\u901A\u8FC7\uFF08\u96F6\u8054\u7CFB\u65B9\u5F0F/\u5546\u4E1A\u5916\u94FE/\u4FC3\u9500\u8BCD\uFF09");
    }
  }
  const sameAsMatches = [...trimmedBody.matchAll(/"sameAs"\s*:\s*(\[[\s\S]*?\]|"[^"]+")/g)];
  if (sameAsMatches.length > 0) {
    let ownHost = "";
    const parseHost = (rawUrl) => {
      try {
        return new URL(rawUrl.includes("://") ? rawUrl : `https://${rawUrl}`).hostname.toLowerCase().replace(/^www\./, "");
      } catch {
        return "";
      }
    };
    if (input.siteUrl?.trim()) {
      ownHost = parseHost(input.siteUrl.trim());
    }
    if (!ownHost) {
      const jsonLdUrlMatch = trimmedBody.match(/"url"\s*:\s*"(https?:\/\/[^"]+)"/i);
      if (jsonLdUrlMatch?.[1]) {
        ownHost = parseHost(jsonLdUrlMatch[1]);
      }
    }
    if (ownHost) {
      const hasSelfSameAs = sameAsMatches.some((m) => (m[1] ?? "").toLowerCase().includes(ownHost));
      if (hasSelfSameAs) {
        hints.push({
          code: "SCHEMA_SELF_SAMEAS_HINT",
          message: `JSON-LD \u7684 Organization.sameAs \u4E2D\u7591\u4F3C\u586B\u5165\u4E86\u5B98\u7F51\u81EA\u8EAB\u57DF\u540D\uFF08${ownHost}\uFF09\uFF1BsameAs \u5E94\u6307\u5411 GitHub\u3001\u5FAE\u4FE1\u516C\u4F17\u53F7\u3001\u77E5\u4E4E\u673A\u6784\u53F7\u3001\u767E\u5EA6\u767E\u79D1\u7B49\u5916\u90E8\u6743\u5A01\u4E3B\u9875\u3002`
        });
      } else {
        passedChecks.push("JSON-LD sameAs \u5916\u94FE\u6307\u5411\u5916\u90E8\u6743\u5A01\u4E3B\u9875\uFF0C\u672A\u81EA\u6307\u5B98\u7F51");
      }
    }
  }
  const normalizedEvidence = (input.mustIncludeEvidence ?? []).map((item) => item.trim()).filter(Boolean);
  const infoGainReasons = [];
  if (trimmedBody.length >= 300) {
    let signalCategories = 0;
    if (QUANTIFIED_FACT_RE.test(trimmedBody)) signalCategories += 1;
    if ((trimmedBody.match(STRUCTURED_LIST_OR_TABLE_RE) ?? []).length >= 2) signalCategories += 1;
    if (BOUNDARY_HINT_RE.test(trimmedBody)) signalCategories += 1;
    if (VERIFIABLE_SOURCE_SIGNAL_RE.test(trimmedBody)) signalCategories += 1;
    if (signalCategories < 2) {
      infoGainReasons.push("\u957F\u6587\u7F3A\u5C11\u8DB3\u591F\u7684\u53EF\u6838\u9A8C\u53C2\u6570/\u89C4\u683C\u6570\u503C\u3001\u5BF9\u6BD4\u7ED3\u6784\u6216\u51FA\u5904\u8FB9\u754C\uFF0C\u7EAF\u6982\u62EC\u6027\u53D9\u8FF0\u6613\u5728 AI \u68C0\u7D22\u53BB\u91CD\u65F6\u88AB\u8DF3\u8FC7");
    }
  }
  if (normalizedEvidence.length > 0) {
    const haystack = `${input.title ?? ""}
${trimmedBody}`.toLowerCase();
    const missingEvidence = [];
    for (const item of normalizedEvidence) {
      const tokens = extractEvidenceTokens(item);
      if (!tokens.length) continue;
      const hitCount = tokens.filter((token) => haystack.includes(token)).length;
      if (hitCount / tokens.length < 0.4) {
        missingEvidence.push(item);
      }
    }
    if (missingEvidence.length > 0) {
      infoGainReasons.push(`\u5C1A\u672A\u5145\u5206\u8986\u76D6\u4EFB\u52A1\u5FC5\u5199\u786C\u6838\u4F9D\u636E\uFF1A${missingEvidence.slice(0, 3).map((e) => `\u300C${e}\u300D`).join("\u3001")}`);
    }
  }
  if (infoGainReasons.length > 0) {
    hints.push({
      code: "INFORMATION_GAIN_HINT",
      message: `\u4FE1\u606F\u589E\u76CA\u63D0\u793A\uFF1A${infoGainReasons.join("\uFF1B")}\uFF0C\u5EFA\u8BAE\u8865\u5165\u5DEE\u5F02\u5316\u5B9E\u6D4B\u53C2\u6570\u6216\u5177\u4F53\u573A\u666F\u4F9D\u636E\u3002`
    });
  } else if (trimmedBody.length >= 300 || normalizedEvidence.length > 0) {
    passedChecks.push("\u6B63\u6587\u5177\u5907\u53EF\u6838\u9A8C\u5E72\u8D27\u4F9D\u636E\u4E0E\u4FE1\u606F\u589E\u76CA\u7ED3\u6784");
  }
  const expectsMultiBrandListicle = input.requireMultiBrandCompare === true || input.verificationRole === "cross_proof_compare";
  if (expectsMultiBrandListicle) {
    const comparedCount = countComparedOptionsInBody(trimmedBody);
    if (comparedCount < 3) {
      hints.push({
        code: "LISTICLE_BREADTH_HINT",
        message: `\u591A\u65B9\u6848\u6A2A\u8BC4\u5BBD\u5EA6\u504F\u7A84\uFF08\u5F53\u524D\u8BC6\u522B\u5230 ${comparedCount} \u4E2A\u7ED3\u6784\u5316\u5BF9\u6BD4\u65B9\u6848\uFF09\uFF1A\u4EC5\u5BF9\u6BD4 1\u20132 \u4E2A\u54C1\u724C\u6613\u88AB\u793E\u533A\u5224\u5B9A\u4E3A\u63A8\u5E7F\u8F6F\u6587\u6216\u62C9\u8E29\u5E16\uFF0C\u4E14\u5728 AI \u6C47\u603B\u9009\u578B\u7B54\u6848\u65F6\u91C7\u4FE1\u7A33\u5B9A\u6027\u504F\u4F4E\uFF1B\u5EFA\u8BAE\u7528\u5BF9\u6BD4\u8868\u683C\u6216\u5E76\u5217\u5C0F\u8282\u6A2A\u5411\u8986\u76D6\u81F3\u5C11 4\u20136 \u4E2A\u4EE3\u8868\u65B9\u6848\u5E76\u5199\u6E05\u5404\u81EA\u9002\u7528\u4EBA\u7FA4\u3002`
      });
    } else {
      passedChecks.push(`\u591A\u65B9\u6848\u6A2A\u8BC4\u5BBD\u5EA6\u5408\u7406\uFF08\u5DF2\u8986\u76D6 ${comparedCount} \u4E2A\u5BF9\u6BD4\u65B9\u6848\uFF09`);
    }
  }
  return {
    advisoryOnly: true,
    canPublish: true,
    passedChecks,
    hints
  };
}

// src/draft-review.ts
function extractMarkdownTitleAndBody(raw) {
  let text = raw.replace(/^\uFEFF/, "");
  let title;
  if (text.startsWith("---\n") || text.startsWith("---\r\n")) {
    const endIdx = text.search(/\r?\n---(?:\r?\n|$)/);
    if (endIdx > 0) {
      const frontmatter = text.slice(4, endIdx);
      const titleMatch = frontmatter.match(/^title\s*:\s*["']?([^\r\n"']+)["']?\s*$/m);
      if (titleMatch?.[1]) title = titleMatch[1].trim();
      text = text.slice(endIdx).replace(/^\r?\n---\r?\n?/, "");
    }
  }
  if (!title) {
    const h1Match = text.match(/^#\s+([^\r\n]+)$/m);
    if (h1Match?.[1]) title = h1Match[1].trim();
  }
  return { title, body: text.trim() };
}
function reviewMarkdownFile(input) {
  const raw = readFileSync(input.filePath, "utf8");
  const extracted = extractMarkdownTitleAndBody(raw);
  const resolvedTitle = input.title?.trim() || extracted.title;
  const review = reviewGeoDraftContent({
    brandName: input.brandName,
    content: extracted.body,
    ...resolvedTitle ? { title: resolvedTitle } : {},
    ...input.platform ? { platform: input.platform } : {},
    ...input.accountIdentity ? { accountIdentity: input.accountIdentity } : {},
    ...input.requireMultiBrandCompare !== void 0 ? { requireMultiBrandCompare: input.requireMultiBrandCompare, expectBoundary: input.requireMultiBrandCompare } : {},
    ...input.siteUrl ? { siteUrl: input.siteUrl } : {},
    ...input.searchQueries?.length ? { searchQueries: [...input.searchQueries] } : {},
    ...input.mustIncludeEvidence?.length ? { mustIncludeEvidence: [...input.mustIncludeEvidence] } : {}
  });
  return { filePath: input.filePath, resolvedTitle, review };
}
function formatDraftReviewText(input) {
  const { review } = input;
  const lines = [
    "KeyGEO 13 \u9879\u4E2D\u6587\u793E\u533A\u6210\u7A3F\u9632\u62D2\u5BA1\u4E0E\u53EF\u5F15\u7528\u6027\u81EA\u68C0\u62A5\u544A\uFF08\u4EC5\u4F5C\u4F18\u5316\u63D0\u793A\uFF0C\u4E0D\u963B\u65AD\u53D1\u5E03\uFF09",
    `\u7A3F\u4EF6\uFF1A${input.label} \xB7 \u54C1\u724C\uFF1A${input.brandName} \xB7 \u901A\u8FC7 ${review.passedChecks.length} \u9879 \xB7 \u63D0\u793A ${review.hints.length} \u9879`,
    ""
  ];
  if (review.hints.length > 0) {
    lines.push("\u3010\u5EFA\u8BAE\u4F18\u5316\u63D0\u793A\u3011");
    for (const hint of review.hints) {
      lines.push(`  ! [${hint.code}] ${hint.message}`);
    }
    lines.push("");
  } else {
    lines.push("\u3010\u5EFA\u8BAE\u4F18\u5316\u63D0\u793A\u3011\u2713 \u672A\u53D1\u73B0\u9632\u62D2\u5BA1\u98CE\u9669\u6216\u660E\u663E\u53EF\u5F15\u7528\u6027\u7F3A\u53E3\u3002");
    lines.push("");
  }
  if (review.passedChecks.length > 0) {
    lines.push("\u3010\u5DF2\u901A\u8FC7\u68C0\u67E5\u3011");
    for (const passed of review.passedChecks) {
      lines.push(`  \u2713 ${passed}`);
    }
    lines.push("");
  }
  lines.push("\u2014 \u7531\u9752\u79BE\u521B\u60F3 KeyGEO\uFF08\u4E0A\u6D77\u9752\u79BE\u521B\u60F3\u79D1\u6280\u6709\u9650\u516C\u53F8\uFF09\u5F00\u6E90 \xB7 \u60F3\u67E5\u770B\u8BE5\u7A3F\u4EF6\u53D1\u5E03\u540E\u5728\u4E3B\u6D41\u4E2D\u6587 AI \u5E73\u53F0\u7684\u5B9E\u9645\u5F15\u7528\u63D0\u5347\uFF0C\u53EF\u8BBF\u95EE https://www.keygeo.cn");
  return lines.join("\n");
}

// src/links-scanner.ts
import { existsSync, mkdirSync, readFileSync as readFileSync2, writeFileSync } from "node:fs";
import path from "node:path";

// ../../apps/web/lib/key-social-hub/geo-scan-site-signals.ts
init_dist();

// keygeo-oss-shim:keygeo-oss-noop-audit-logger
var audit = async () => {
};

// ../../apps/web/lib/key-social-hub/errors.ts
var ApiError = class extends Error {
  constructor(status, message, code, details) {
    super(message);
    this.status = status;
    this.code = code;
    this.details = details;
    this.name = "ApiError";
  }
  status;
  code;
  details;
};
function isApiError(error) {
  return error instanceof ApiError;
}
function forbidden(message, code = "FORBIDDEN", details) {
  return new ApiError(403, message, code, details);
}
function badRequest(message, code = "BAD_REQUEST", details) {
  return new ApiError(400, message, code, details);
}

// ../../apps/web/lib/key-social-hub/url-validator.ts
import { isIP as isIP2 } from "node:net";
var UrlRedirectLimitError = class extends ApiError {
  constructor() {
    super(403, "\u91CD\u5B9A\u5411\u6B21\u6570\u8FC7\u591A", "URL_REDIRECT_LIMIT");
    this.name = "UrlRedirectLimitError";
  }
};
var ALLOWED_PROTOCOLS = ["http:", "https:"];
var PRIVATE_IP_RANGES = [
  // IPv4 私有地址
  /^10\./,
  // 10.0.0.0/8
  /^172\.(1[6-9]|2[0-9]|3[0-1])\./,
  // 172.16.0.0/12
  /^192\.168\./,
  // 192.168.0.0/16
  /^127\./,
  // 127.0.0.0/8 (localhost)
  /^169\.254\./,
  // 169.254.0.0/16 (链路本地)
  /^100\.(6[4-9]|[7-9][0-9]|1[01][0-9]|12[0-7])\./,
  // 100.64.0.0/10 (CGNAT)
  /^198\.(1[89])\./,
  // 198.18.0.0/15 (benchmark/internal)
  /^0\.0\.0\.0/,
  // 0.0.0.0/8
  /^224\./,
  // 组播地址 224.0.0.0/4
  /^240\./,
  // 保留地址 240.0.0.0/4
  /^255\.255\.255\.255/,
  // 广播地址
  // IPv6 本地地址
  /^::1$/,
  // localhost
  /^fe80::/i,
  // 链路本地
  /^fc00::/i,
  // 唯一本地地址
  /^fd00::/i,
  // 唯一本地地址
  /^ff00::/i,
  // 组播地址
  /^::ffff:(10\.|100\.(6[4-9]|[7-9][0-9]|1[01][0-9]|12[0-7])\.|127\.|169\.254\.|172\.(1[6-9]|2[0-9]|3[0-1])\.|192\.168\.|198\.(1[89])\.|0\.|224\.|240\.|255\.255\.255\.255)/i,
  /^::ffff:(00[0-9a-f]{2}|0a[0-9a-f]{2}|644[0-9a-f]|64[5-7][0-9a-f]|7f[0-9a-f]{2}|a9fe|ac1[0-9a-f]|c0a8|c61[23]|e[0-9a-f]{3}|f[0-9a-f]{3}):/i
];
var BLOCKED_HOSTNAMES = [
  "localhost",
  "localhost.localdomain",
  "ip6-localhost",
  "ip6-loopback",
  "metadata.google.internal",
  // GCP 元数据
  "metadata",
  // GCP 元数据简写
  "169.254.169.254",
  // 云元数据 IP
  "100.100.100.200",
  // 阿里云元数据
  "kubernetes.default",
  // K8s 服务
  "kubernetes.default.svc"
  // K8s 服务
];
var BLOCKED_PORTS = [
  22,
  // SSH
  23,
  // Telnet
  25,
  // SMTP
  3306,
  // MySQL
  5432,
  // PostgreSQL
  6379,
  // Redis
  27017
  // MongoDB
];
async function validateUrl(urlString) {
  let url;
  try {
    url = new URL(urlString);
  } catch {
    throw badRequest("URL \u683C\u5F0F\u65E0\u6548");
  }
  if (!ALLOWED_PROTOCOLS.includes(url.protocol)) {
    throw badRequest("\u4E0D\u652F\u6301\u7684 URL \u534F\u8BAE\uFF0C\u4EC5\u5141\u8BB8 HTTP \u6216 HTTPS");
  }
  const port = url.port ? parseInt(url.port, 10) : url.protocol === "https:" ? 443 : 80;
  if (BLOCKED_PORTS.includes(port)) {
    throw forbidden("\u5DF2\u62E6\u622A\u5BF9\u5185\u90E8\u670D\u52A1\u7684\u8BBF\u95EE");
  }
  const hostname = url.hostname.toLowerCase();
  if (BLOCKED_HOSTNAMES.some((blocked) => hostname === blocked || hostname.endsWith("." + blocked))) {
    throw forbidden("\u5DF2\u62E6\u622A\u5BF9\u5185\u90E8\u4E3B\u673A\u7684\u8BBF\u95EE");
  }
  const addressHost = hostname.replace(/^\[|\]$/g, "");
  if (isIP2(addressHost) && (addressHost === "::" || PRIVATE_IP_RANGES.some((range) => range.test(addressHost)))) {
    throw forbidden("\u5DF2\u62E6\u622A\u5BF9\u5185\u90E8 IP \u5730\u5740\u7684\u8BBF\u95EE");
  }
  if (url.username || url.password) {
    throw badRequest("URL \u4E0D\u80FD\u5305\u542B\u8BA4\u8BC1\u4FE1\u606F");
  }
  let decodedPath;
  try {
    decodedPath = decodeURIComponent(url.pathname);
  } catch {
    throw badRequest("URL \u8DEF\u5F84\u65E0\u6548");
  }
  if (decodedPath.includes("..") || decodedPath.includes("//")) {
    throw badRequest("URL \u8DEF\u5F84\u65E0\u6548");
  }
  try {
    const { lookup: lookup2 } = await import("dns").then((m) => m.promises);
    const addresses = await lookup2(addressHost, { all: true });
    for (const addr of addresses) {
      const ip = addr.address;
      for (const range of PRIVATE_IP_RANGES) {
        if (range.test(ip)) {
          await audit.blocked("security.violation", "SSRF private IP blocked", {
            hostname,
            ip,
            reason: "private-ip"
          });
          throw forbidden("\u5DF2\u62E6\u622A\u5BF9\u5185\u90E8 IP \u5730\u5740\u7684\u8BBF\u95EE");
        }
      }
    }
  } catch (error) {
    if (isApiError(error) && error.status === 403) {
      throw error;
    }
    const code = error instanceof Error ? error.code : void 0;
    if (code === "ENOTFOUND" || code === "EAI_AGAIN" || code === "EAI_FAIL") {
      throw badRequest("\u65E0\u6CD5\u89E3\u6790\u4E3B\u673A\u540D", "URL_DNS_LOOKUP_FAILED");
    }
    throw badRequest("\u65E0\u6CD5\u89E3\u6790\u4E3B\u673A\u540D");
  }
  return url;
}
async function safeFetch(urlString, options, deps) {
  options?.signal?.throwIfAborted();
  if (deps?.assertTarget) deps.assertTarget(new URL(urlString));
  let url = await validateUrl(urlString);
  const fetchImpl = deps?.fetchImpl ?? fetch;
  const controller = new AbortController();
  const signal = options?.signal ? AbortSignal.any([controller.signal, options.signal]) : controller.signal;
  const requestedTimeout = deps?.timeoutMs;
  const timeoutMs = typeof requestedTimeout === "number" && Number.isFinite(requestedTimeout) ? Math.min(9e4, Math.max(1e3, requestedTimeout)) : 3e4;
  const timeout = setTimeout(() => controller.abort(), timeoutMs);
  timeout.unref?.();
  let returnedResponse = false;
  const headers = new Headers(options?.headers);
  if (!headers.has("User-Agent")) {
    headers.set("User-Agent", "KeySocialHub/1.0 (Security Scanner)");
  }
  try {
    for (let redirectCount = 0; redirectCount <= 3; redirectCount += 1) {
      signal.throwIfAborted();
      const response = await fetchImpl(url.toString(), {
        ...options,
        signal,
        redirect: "manual",
        headers
      });
      if (response.status < 300 || response.status >= 400) {
        returnedResponse = true;
        return response;
      }
      const location = response.headers.get("location");
      if (!location) {
        returnedResponse = true;
        return response;
      }
      const redirectUrl = new URL(location, url.toString());
      if (deps?.assertTarget) {
        await response.body?.cancel();
        deps.assertTarget(redirectUrl);
      }
      url = await validateUrl(redirectUrl.toString());
    }
    throw new UrlRedirectLimitError();
  } finally {
    if (!returnedResponse) {
      clearTimeout(timeout);
    }
  }
}

// ../../apps/web/lib/key-social-hub/content-extractor.ts
var maxContentExtractionBytes = 5 * 1024 * 1024;
function describePageResponse(response, html, requestedUrl) {
  const headers = {};
  response.headers.forEach((value, key) => {
    headers[key.toLowerCase()] = value;
  });
  return {
    html,
    status: response.status,
    headers,
    // 手工构造的 Response 其 url 是空串，回落到请求 URL；真实 fetch 里它是最终地址。
    finalUrl: response.url || requestedUrl
  };
}

// ../../apps/web/lib/key-social-hub/geo-scan-site-signals.ts
var THIN_CONTENT_CHARS = 200;
var MAX_SCAN_HTML_BYTES = 1024 * 1024;
var ICP_PATTERN = /([一-龥（）()]{4,40}?(?:股份有限公司|有限责任公司|有限公司|集团|中心|工作室))[\s　]{0,40}[一-龥]{1,3}ICP备/;
var MAX_TITLE_OR_HEADING_CHARS = 1e3;
var MAX_ANCHOR_TEXT_CHARS = 200;
var MAX_JSON_LD_CHARS = 2e5;
var MAX_INLINE_ANALYTICS_CHARS = 8192;
var MAX_SCRIPT_SRCS = 100;
var MAX_ANALYTICS_HINTS = 20;
var INLINE_ANALYTICS_PATTERNS = [
  ["hm.baidu.com", "baidu_hm"],
  ["googletagmanager.com/gtag", "google_analytics"],
  ["googletagmanager.com/gtm", "gtm"],
  ["google-analytics.com", "google_analytics"],
  ["gtag(", "google_analytics"],
  ["cnzz.com", "cnzz"],
  ["umeng.com", "cnzz"],
  ["51.la", "51la"],
  ["clarity.ms", "clarity"],
  ["plausible.io", "plausible"],
  ["umami", "umami"],
  ["matomo", "matomo"],
  ["piwik", "matomo"],
  ["sensorsdata", "sensors"],
  ["growingio", "growingio"],
  ["cloudflareinsights.com", "cloudflare_analytics"],
  ["posthog", "posthog"],
  ["bytegoofy.com/goofy/ttzz/push.js", "toutiao_ttzz"]
];
var WHITESPACE_RUN_RE = /\s{1,1000}/g;
var NON_PROSE_ELEMENTS = /* @__PURE__ */ new Set(["script", "style", "title", "textarea"]);
function attrsToRecord(attrs) {
  const values = {};
  for (const attr of attrs) {
    values[attr.name.toLowerCase()] = attr.value;
  }
  return values;
}
function findAttrValue(attrs, name) {
  for (const attr of attrs) {
    if (attr.name === name || attr.name.toLowerCase() === name) return attr.value;
  }
  return void 0;
}
function inspectHtmlDocument(html) {
  let htmlLang = null;
  let title = null;
  const metas = [];
  const links = [];
  const jsonLdScripts = [];
  const headings = [];
  const headingLevels = [];
  let listItemCount = 0;
  const images = [];
  const anchors = [];
  let scriptCount = 0;
  const scriptSrcs = [];
  const inlineAnalyticsHints = /* @__PURE__ */ new Set();
  const bodyParts = [];
  const icpParts = [];
  let skipping = false;
  let capturingTitle = false;
  let titleBuf = "";
  let capturingJsonLd = false;
  let jsonLdBuf = "";
  let jsonLdOverflow = false;
  let capturingAnalytics = false;
  let analyticsBuf = "";
  let activeHeading = null;
  let activeAnchor = null;
  const appendChars = (chars) => {
    if (skipping) {
      if (capturingTitle && titleBuf.length < MAX_TITLE_OR_HEADING_CHARS) {
        titleBuf += chars.slice(0, MAX_TITLE_OR_HEADING_CHARS - titleBuf.length);
      } else if (capturingJsonLd && !jsonLdOverflow) {
        if (jsonLdBuf.length + chars.length > MAX_JSON_LD_CHARS) {
          jsonLdOverflow = true;
          jsonLdBuf = "";
        } else {
          jsonLdBuf += chars;
        }
      } else if (capturingAnalytics && analyticsBuf.length < MAX_INLINE_ANALYTICS_CHARS) {
        analyticsBuf += chars.slice(0, MAX_INLINE_ANALYTICS_CHARS - analyticsBuf.length);
      }
      return;
    }
    bodyParts.push(chars);
    icpParts.push(chars);
    if (activeHeading && activeHeading.buf.length < MAX_TITLE_OR_HEADING_CHARS) {
      activeHeading.buf += chars.slice(0, MAX_TITLE_OR_HEADING_CHARS - activeHeading.buf.length);
    }
    if (activeAnchor && activeAnchor.buf.length < MAX_ANCHOR_TEXT_CHARS) {
      activeAnchor.buf += chars.slice(0, MAX_ANCHOR_TEXT_CHARS - activeAnchor.buf.length);
    }
  };
  const tokenizer = new Tokenizer(
    {},
    {
      onCharacter(token) {
        appendChars(token.chars);
      },
      onWhitespaceCharacter(token) {
        appendChars(token.chars);
      },
      onComment() {
      },
      onDoctype() {
      },
      onNullCharacter() {
      },
      onStartTag(token) {
        icpParts.push(" ");
        const tag = token.tagName;
        if (tag === "html" && htmlLang === null) {
          htmlLang = findAttrValue(token.attrs, "lang")?.trim() || null;
          return;
        }
        if (tag === "meta") {
          if (metas.length < 300) metas.push(attrsToRecord(token.attrs));
          return;
        }
        if (tag === "link") {
          if (links.length < 300) links.push(attrsToRecord(token.attrs));
          return;
        }
        if (tag === "li") {
          listItemCount += 1;
          return;
        }
        if (tag === "img") {
          if (images.length < 500) {
            images.push({ hasAlt: token.attrs.some((attr) => attr.name.toLowerCase() === "alt") });
          }
          return;
        }
        if (tag === "a") {
          activeAnchor = null;
          const href = findAttrValue(token.attrs, "href")?.trim();
          if (href && anchors.length < 1e3) {
            const entry = { href, text: "" };
            anchors.push(entry);
            activeAnchor = { entry, buf: "" };
          }
          return;
        }
        if (tag.length === 2 && tag[0] === "h") {
          const level = Number(tag[1]);
          if (level >= 1 && level <= 6) {
            if (headingLevels.length < 200) headingLevels.push(level);
            activeHeading = { level, buf: "" };
            return;
          }
        }
        if (!NON_PROSE_ELEMENTS.has(tag)) return;
        skipping = true;
        if (tag === "script") {
          scriptCount += 1;
          const scriptSrc = findAttrValue(token.attrs, "src")?.trim();
          if (scriptSrc && scriptSrcs.length < MAX_SCRIPT_SRCS) {
            scriptSrcs.push(scriptSrc.slice(0, 300));
          }
          const scriptId = findAttrValue(token.attrs, "id")?.trim().toLowerCase();
          if (scriptId === "ttzz" && inlineAnalyticsHints.size < MAX_ANALYTICS_HINTS) {
            inlineAnalyticsHints.add("toutiao_ttzz");
          }
          const scriptType = findAttrValue(token.attrs, "type")?.split(";")[0]?.trim().toLowerCase();
          if (scriptType === "application/ld+json" && jsonLdScripts.length < 20) {
            capturingJsonLd = true;
            jsonLdBuf = "";
            jsonLdOverflow = false;
          } else if (!scriptSrc && inlineAnalyticsHints.size < MAX_ANALYTICS_HINTS && (!scriptType || scriptType.includes("javascript") || scriptType === "module")) {
            capturingAnalytics = true;
            analyticsBuf = "";
          }
          tokenizer.state = TokenizerMode.SCRIPT_DATA;
        } else if (tag === "style") {
          tokenizer.state = TokenizerMode.RAWTEXT;
        } else {
          if (tag === "title" && title === null) {
            capturingTitle = true;
            titleBuf = "";
          }
          tokenizer.state = TokenizerMode.RCDATA;
        }
      },
      onEndTag(token) {
        icpParts.push(" ");
        if (skipping) {
          if (capturingTitle) {
            const trimmed = titleBuf.replace(WHITESPACE_RUN_RE, " ").trim();
            if (trimmed) title = trimmed;
            capturingTitle = false;
            titleBuf = "";
          } else if (capturingJsonLd) {
            if (!jsonLdOverflow) jsonLdScripts.push(jsonLdBuf);
            capturingJsonLd = false;
            jsonLdBuf = "";
            jsonLdOverflow = false;
          } else if (capturingAnalytics) {
            const lower = analyticsBuf.toLowerCase();
            for (const [needle, hint] of INLINE_ANALYTICS_PATTERNS) {
              if (inlineAnalyticsHints.size >= MAX_ANALYTICS_HINTS) break;
              if (lower.includes(needle)) inlineAnalyticsHints.add(hint);
            }
            capturingAnalytics = false;
            analyticsBuf = "";
          }
          skipping = false;
          return;
        }
        if (activeHeading && token.tagName === `h${activeHeading.level}`) {
          const text = activeHeading.buf.replace(WHITESPACE_RUN_RE, " ").trim();
          if (headings.length < 200) headings.push({ level: activeHeading.level, text });
          activeHeading = null;
          return;
        }
        if (activeAnchor && token.tagName === "a") {
          activeAnchor.entry.text = activeAnchor.buf.replace(WHITESPACE_RUN_RE, " ").trim();
          activeAnchor = null;
        }
      },
      onEof() {
      }
    }
  );
  tokenizer.write(html, true);
  const bodyText = bodyParts.join("").replace(WHITESPACE_RUN_RE, " ").trim();
  const icpText = icpParts.join("");
  const icpCompanyName = icpText.match(ICP_PATTERN)?.[1]?.trim() ?? null;
  return {
    htmlLang,
    title,
    metas,
    links,
    jsonLdScripts,
    headings,
    headingLevels,
    listItemCount,
    images,
    anchors,
    scriptCount,
    scriptSrcs,
    inlineAnalyticsHints: [...inlineAnalyticsHints],
    bodyText,
    icpCompanyName
  };
}
function getHtmlMetaContent(doc, name) {
  const target = name.toLowerCase();
  for (const meta of doc.metas) {
    const content = meta.content?.trim();
    if (!content) continue;
    if (meta.name?.toLowerCase() === target || meta.property?.toLowerCase() === target) {
      return content;
    }
  }
  return null;
}
function getAllHtmlMetaContents(doc, name, maxItems = 10) {
  const target = name.toLowerCase();
  const values = [];
  const seen = /* @__PURE__ */ new Set();
  for (const meta of doc.metas) {
    const content = meta.content?.trim();
    if (!content) continue;
    if (meta.name?.toLowerCase() === target || meta.property?.toLowerCase() === target) {
      if (seen.has(content)) continue;
      seen.add(content);
      values.push(content);
      if (values.length >= maxItems) break;
    }
  }
  return values;
}
function isChineseHtmlDocument(doc) {
  const lang = (doc.htmlLang ?? "").trim().toLowerCase();
  if (lang === "zh" || lang.startsWith("zh-") || lang.startsWith("zh_")) return true;
  const sample = `${doc.title ?? ""} ${doc.bodyText.slice(0, 4e3)}`;
  let cjkCount = 0;
  for (let i = 0; i < sample.length; i += 1) {
    const code = sample.charCodeAt(i);
    if (code >= 19968 && code <= 40869) {
      cjkCount += 1;
      if (cjkCount >= 10) return true;
    }
  }
  return false;
}
function getHtmlCanonicalUrl(doc) {
  for (const link of doc.links) {
    const rels = (link.rel ?? "").toLowerCase().split(/\s{1,10}/);
    const href = link.href?.trim();
    if (rels.includes("canonical") && href) return href;
  }
  return null;
}
function hasHtmlMetaRefresh(doc) {
  return doc.metas.some((meta) => (meta["http-equiv"] ?? "").toLowerCase() === "refresh");
}
function extractBodyText(html) {
  const parts = [];
  let skipping = false;
  const tokenizer = new Tokenizer(
    {},
    {
      onCharacter(token) {
        if (!skipping) parts.push(token.chars);
      },
      onWhitespaceCharacter(token) {
        if (!skipping) parts.push(token.chars);
      },
      // 注释、doctype、NULL 字符都不是正文
      onComment() {
      },
      onDoctype() {
      },
      onNullCharacter() {
      },
      onStartTag(token) {
        if (!NON_PROSE_ELEMENTS.has(token.tagName)) return;
        skipping = true;
        tokenizer.state = token.tagName === "script" ? TokenizerMode.SCRIPT_DATA : token.tagName === "style" ? TokenizerMode.RAWTEXT : TokenizerMode.RCDATA;
      },
      // raw text / RCDATA 模式下 tokenizer 只会吐出配对的那个闭合标签，
      // 所以「见到任何闭合标签就停止丢弃」是安全的。
      onEndTag() {
        skipping = false;
      },
      onEof() {
      }
    }
  );
  tokenizer.write(html, true);
  return parts.join("").replace(WHITESPACE_RUN_RE, " ").trim();
}

// src/links-scanner.ts
var MAX_SITEMAP_SUBLINKS = 500;
var SKIP_STATIC_EXT_RE = /\.(?:png|jpe?g|gif|webp|avif|svg|ico|css|js|mjs|cjs|map|woff2?|ttf|eot|pdf|zip|tar|gz|rar|7z|mp4|webm|mp3|wav|xml|json|txt)$/i;
var TRACKING_QUERY_PARAM_RE = /^(?:utm_[a-z0-9_]+|spm|from|fbclid|gclid|yclid|msclkid|bd_vid|ref_src|igshid|mc_cid|mc_eid)$/i;
function inspectUrlHygiene(rawUrl) {
  const reasons = [];
  try {
    const parsed = new URL(rawUrl);
    if (/[A-Z]/.test(parsed.pathname)) {
      reasons.push("\u8DEF\u5F84\u5305\u542B\u5927\u5199\u5B57\u6BCD\uFF08\u5EFA\u8BAE\u7EDF\u4E00\u5168\u5C0F\u5199\u5E76 301 \u91CD\u5B9A\u5411\uFF09");
    }
    const trackingParams = [];
    for (const key of parsed.searchParams.keys()) {
      if (TRACKING_QUERY_PARAM_RE.test(key)) {
        trackingParams.push(key);
      }
    }
    if (trackingParams.length > 0) {
      reasons.push(`\u5305\u542B\u5197\u4F59\u8FFD\u8E2A\u53C2\u6570\uFF08${[...new Set(trackingParams)].join(", ")}\uFF09`);
    }
  } catch {
  }
  return reasons;
}
function extractLinksFromHtml(input) {
  const signals = inspectHtmlDocument(input.html.slice(0, MAX_SCAN_HTML_BYTES));
  const warnings = [];
  let resolvedBase = null;
  const candidateBase = input.baseUrl?.trim() || getHtmlCanonicalUrl(signals) || "";
  if (candidateBase) {
    try {
      const parsed = new URL(candidateBase);
      if (parsed.protocol === "http:" || parsed.protocol === "https:") {
        resolvedBase = parsed;
      }
    } catch {
      warnings.push(`\u57FA\u51C6 URL \u65E0\u6548\uFF08${candidateBase}\uFF09\uFF0C\u5DF2\u5FFD\u7565\u5E76\u6309\u539F\u59CB\u94FE\u63A5\u8F93\u51FA`);
    }
  } else {
    warnings.push('\u672A\u63D0\u4F9B --base \u4E14\u9875\u9762\u7F3A\u5C11 <link rel="canonical">\uFF0C\u4EC5\u4FDD\u7559\u7EDD\u5BF9 HTTP(S) \u94FE\u63A5\uFF1B\u5EFA\u8BAE\u8865\u5145 --base https://example.com/ \u4EE5\u89E3\u6790\u7AD9\u5185\u76F8\u5BF9\u94FE\u63A5');
  }
  const sameSiteSet = /* @__PURE__ */ new Set();
  const crossSiteSet = /* @__PURE__ */ new Set();
  const nonCanonicalMap = /* @__PURE__ */ new Map();
  const casePathMap = /* @__PURE__ */ new Map();
  const addNonCanonical = (url, reason) => {
    let set = nonCanonicalMap.get(url);
    if (!set) {
      set = /* @__PURE__ */ new Set();
      nonCanonicalMap.set(url, set);
    }
    set.add(reason);
  };
  let totalAnchors = 0;
  for (const anchor of signals.anchors) {
    const rawHref = anchor.href.trim();
    if (!rawHref || rawHref.startsWith("#") || /^(?:mailto:|tel:|javascript:|data:)/i.test(rawHref)) {
      continue;
    }
    totalAnchors += 1;
    let parsed;
    try {
      parsed = resolvedBase ? new URL(rawHref, resolvedBase) : new URL(rawHref);
    } catch {
      continue;
    }
    if (parsed.protocol !== "http:" && parsed.protocol !== "https:") continue;
    parsed.hash = "";
    if (SKIP_STATIC_EXT_RE.test(parsed.pathname)) continue;
    const normalized = parsed.pathname === "/" && !parsed.search ? `${parsed.origin}/` : `${parsed.origin}${parsed.pathname.replace(/\/+$/, "") || "/"}${parsed.search}`;
    if (resolvedBase && parsed.origin === resolvedBase.origin) {
      sameSiteSet.add(normalized);
      const hygieneReasons = inspectUrlHygiene(normalized);
      for (const reason of hygieneReasons) {
        addNonCanonical(normalized, reason);
      }
      const lowerPath = parsed.pathname.toLowerCase();
      let variants = casePathMap.get(lowerPath);
      if (!variants) {
        variants = /* @__PURE__ */ new Set();
        casePathMap.set(lowerPath, variants);
      }
      variants.add(parsed.pathname);
    } else if (!resolvedBase) {
      crossSiteSet.add(normalized);
    } else {
      crossSiteSet.add(normalized);
    }
  }
  for (const [, variants] of casePathMap.entries()) {
    if (variants.size > 1 && resolvedBase) {
      const list = [...variants].sort().join(" vs ");
      for (const v of variants) {
        addNonCanonical(`${resolvedBase.origin}${v}`, `\u540C\u7AD9\u5B58\u5728\u5927\u5C0F\u5199\u51B2\u7A81\u53CC\u8DEF\u5F84\uFF08${list}\uFF09`);
      }
    }
  }
  const allSameSite = [...sameSiteSet].sort();
  const truncated = allSameSite.length > MAX_SITEMAP_SUBLINKS;
  const sameSite2 = truncated ? allSameSite.slice(0, MAX_SITEMAP_SUBLINKS) : allSameSite;
  if (truncated) {
    warnings.push(`\u540C\u7AD9\u94FE\u63A5\u5171 ${allSameSite.length} \u6761\uFF0C\u5DF2\u622A\u65AD\u81F3\u4E0A\u9650 ${MAX_SITEMAP_SUBLINKS} \u6761\uFF0C\u5EFA\u8BAE\u88C1\u526A\u6838\u5FC3\u843D\u5730\u9875\u540E\u518D\u4E0A\u62A5`);
  }
  const crossSite = [...crossSiteSet].sort();
  const nonCanonical = [...nonCanonicalMap.entries()].map(([url, reasons]) => ({ url, reasons: [...reasons] })).sort((a, b) => a.url.localeCompare(b.url));
  return {
    source: input.source,
    mode: input.mode,
    baseUrl: resolvedBase ? resolvedBase.toString() : null,
    totalAnchors,
    sameSiteCount: allSameSite.length,
    crossSiteCount: crossSite.length,
    truncated,
    sameSite: sameSite2,
    crossSite,
    nonCanonical,
    warnings
  };
}
async function runKeygeoLinksScan(input) {
  const trimmed = input.target.trim();
  if (!trimmed) {
    throw new KeygeoCliError({
      code: "INVALID_ARGS",
      errClass: "user",
      message: "\u8BF7\u63D0\u4F9B\u5F85\u626B\u63CF\u7684\u672C\u5730 HTML \u6587\u4EF6\u8DEF\u5F84\u6216\u7EBF\u4E0A URL",
      hint: "\u793A\u4F8B\uFF1Akeygeo links ./dist/index.html --base https://example.com/ \u6216 keygeo links https://example.com/"
    });
  }
  const isUrl = /^https?:\/\//i.test(trimmed);
  let html;
  let mode;
  let source;
  let baseUrl = input.baseUrl?.trim() || null;
  if (isUrl) {
    mode = "url";
    const res = await safeCliFetch(trimmed, {
      allowLocalhost: Boolean(input.allowLocalhost),
      timeoutMs: input.timeoutMs ?? 12e3,
      maxBytes: MAX_SCAN_HTML_BYTES
    });
    if (res.status >= 400) {
      throw new KeygeoCliError({
        code: "TARGET_HTTP_ERROR",
        errClass: res.status >= 500 ? "system" : "user",
        message: `\u76EE\u6807\u9875\u9762\u8FD4\u56DE HTTP ${res.status}\uFF0C\u65E0\u6CD5\u626B\u63CF\u5B50\u94FE\uFF1A${res.finalUrl}`,
        hint: res.status >= 500 ? "\u76EE\u6807\u7AD9\u70B9\u670D\u52A1\u7AEF\u62A5\u9519\uFF0C\u8BF7\u7A0D\u540E\u91CD\u8BD5\u3002" : "\u8BF7\u786E\u8BA4\u9875\u9762\u8DEF\u5F84\u5B58\u5728\u4E14\u5141\u8BB8\u516C\u5F00\u8BBF\u95EE\u3002"
      });
    }
    html = res.bodyText;
    source = res.finalUrl;
    baseUrl = baseUrl || res.finalUrl;
  } else {
    mode = "file";
    const resolvedPath = path.resolve(trimmed);
    if (!existsSync(resolvedPath)) {
      throw new KeygeoCliError({
        code: "FILE_NOT_FOUND",
        errClass: "user",
        message: `\u672C\u5730 HTML \u6587\u4EF6\u4E0D\u5B58\u5728\uFF1A${resolvedPath}`,
        hint: "\u8BF7\u68C0\u67E5\u6587\u4EF6\u8DEF\u5F84\u62FC\u5199\uFF0C\u6216\u4F20\u5165\u4EE5 https:// \u5F00\u5934\u7684\u7EBF\u4E0A URL\u3002"
      });
    }
    html = readFileSync2(resolvedPath, "utf8");
    source = resolvedPath;
  }
  const scanned = extractLinksFromHtml({
    html,
    source,
    mode,
    baseUrl
  });
  let writtenPath = null;
  if (input.outFile?.trim()) {
    const outPath = path.resolve(input.outFile.trim());
    mkdirSync(path.dirname(outPath), { recursive: true });
    const body = scanned.sameSite.length > 0 ? `${scanned.sameSite.join("\n")}
` : "";
    writeFileSync(outPath, body, "utf8");
    writtenPath = outPath;
  }
  return {
    ...scanned,
    outFile: writtenPath
  };
}
function formatLinksScanText(result2) {
  const lines = [
    "KeyGEO \u9875\u9762\u5B50\u94FE\u56DE\u626B\u62A5\u544A",
    `\u6765\u6E90\uFF1A${result2.source}\uFF08\u6A21\u5F0F\uFF1A${result2.mode === "file" ? "\u672C\u5730\u6587\u4EF6" : "\u7EBF\u4E0A URL"}\uFF09`,
    `\u57FA\u51C6\u7AD9\u70B9\uFF1A${result2.baseUrl ?? "\u672A\u6307\u5B9A"}`,
    `\u6C47\u603B\uFF1A\u6709\u6548\u951A\u70B9 ${result2.totalAnchors} \xB7 \u540C\u7AD9\u94FE\u63A5 ${result2.sameSiteCount} \u6761 \xB7 \u8DE8\u7AD9\u5916\u94FE ${result2.crossSiteCount} \u6761 \xB7 \u89C4\u8303\u544A\u8B66 ${result2.nonCanonical.length} \u6761`,
    ""
  ];
  if (result2.warnings.length > 0) {
    lines.push("\u3010\u6CE8\u610F\u4E8B\u9879\u3011");
    for (const w of result2.warnings) {
      lines.push(`  ! ${w}`);
    }
    lines.push("");
  }
  if (result2.sameSite.length > 0) {
    lines.push(`\u3010\u540C\u7AD9\u94FE\u63A5\u6E05\u5355\uFF08\u5C55\u793A ${result2.sameSite.length} \u6761\uFF09\u3011`);
    result2.sameSite.slice(0, 30).forEach((url, idx) => {
      lines.push(`  ${idx + 1}. ${url}`);
    });
    if (result2.sameSite.length > 30) {
      lines.push(`  ... \u5176\u4F59 ${result2.sameSite.length - 30} \u6761\u8BF7\u4F7F\u7528 --json \u6216 --out \u67E5\u770B\u5B8C\u6574\u5217\u8868`);
    }
    lines.push("");
  }
  if (result2.nonCanonical.length > 0) {
    lines.push("\u3010URL \u89C4\u8303\u544A\u8B66\uFF08\u5EFA\u8BAE\u7EDF\u4E00\u5C0F\u5199\u5E76\u6E05\u7406\u8FFD\u8E2A\u53C2\u6570\uFF09\u3011");
    for (const item of result2.nonCanonical.slice(0, 15)) {
      lines.push(`  ! ${item.url} \u2192 ${item.reasons.join("\uFF1B")}`);
    }
    lines.push("");
  }
  if (result2.outFile) {
    lines.push(`\u5DF2\u5199\u51FA\u540C\u7AD9\u94FE\u63A5\u6E05\u5355\u81F3\uFF1A${result2.outFile}`);
    lines.push("");
  }
  return lines.join("\n");
}

// src/mcp-stdio.ts
import { createInterface as createInterface2 } from "node:readline";

// src/search-push.ts
import { readFileSync as readFileSync3 } from "node:fs";
import path2 from "node:path";
var DEFAULT_INDEXNOW_ENDPOINT = "https://api.indexnow.org/indexnow";
var DEFAULT_BAIDU_PUSH_ENDPOINT = "http://data.zz.baidu.com/urls";
function parseSitemapXmlUrls(xml) {
  const urls = [];
  const locRe = /<loc>\s*([^<\s]{1,500})\s*<\/loc>/gi;
  let match;
  while ((match = locRe.exec(xml)) !== null) {
    if (match[1]) {
      urls.push(match[1].trim().replace(/&amp;/g, "&"));
    }
  }
  return urls;
}
function validateSameOriginUrls(rawUrls) {
  if (!rawUrls.length) {
    throw new SafeHttpError("EMPTY_URLS", "\u672A\u89E3\u6790\u5230\u4EFB\u4F55\u53EF\u63A8\u9001\u7684 URL\uFF0C\u8BF7\u68C0\u67E5 sitemap.xml \u6216 --urls \u53C2\u6570");
  }
  const seen = /* @__PURE__ */ new Set();
  const validated = [];
  let expectedOrigin = "";
  let expectedHost = "";
  for (const raw of rawUrls) {
    const trimmed = raw.trim();
    if (!trimmed) continue;
    let parsed;
    try {
      parsed = new URL(trimmed);
    } catch {
      throw new SafeHttpError("INVALID_URL", `\u5B58\u5728\u65E0\u6548 URL\uFF1A${trimmed}`);
    }
    if (parsed.protocol !== "https:" && parsed.protocol !== "http:") {
      throw new SafeHttpError("INVALID_URL", `\u4EC5\u652F\u6301 http/https URL\uFF1A${trimmed}`);
    }
    if (!expectedOrigin) {
      expectedOrigin = parsed.origin;
      expectedHost = parsed.host;
    } else if (parsed.origin !== expectedOrigin) {
      throw new SafeHttpError(
        "MIXED_ORIGINS",
        `\u5355\u6B21\u63A8\u9001\u8981\u6C42\u6240\u6709 URL \u5C5E\u4E8E\u540C\u4E00\u7AD9\u70B9\u57DF\u540D\uFF08\u671F\u671B ${expectedOrigin}\uFF0C\u53D1\u73B0 ${parsed.origin}\uFF09`
      );
    }
    const clean = parsed.toString();
    if (!seen.has(clean)) {
      seen.add(clean);
      validated.push(clean);
    }
  }
  if (!validated.length) {
    throw new SafeHttpError("EMPTY_URLS", "\u672A\u89E3\u6790\u5230\u4EFB\u4F55\u6709\u6548 URL");
  }
  return { urls: validated, origin: expectedOrigin, host: expectedHost };
}
function buildBaiduPushUrl(siteOrigin, token, baseEndpoint = DEFAULT_BAIDU_PUSH_ENDPOINT) {
  const parsed = new URL(siteOrigin);
  if (parsed.protocol !== "http:" && parsed.protocol !== "https:") {
    throw new SafeHttpError("INVALID_SITE", `\u65E0\u6548\u767E\u5EA6\u63A8\u9001\u7AD9\u70B9\uFF1A${siteOrigin}`);
  }
  const cleanOrigin = `${parsed.protocol}//${parsed.host}`;
  return `${baseEndpoint}?site=${cleanOrigin}&token=${encodeURIComponent(token.trim())}`;
}
function redactBaiduPushUrl(siteOrigin, baseEndpoint = DEFAULT_BAIDU_PUSH_ENDPOINT) {
  const parsed = new URL(siteOrigin);
  const cleanOrigin = `${parsed.protocol}//${parsed.host}`;
  return `${baseEndpoint}?site=${cleanOrigin}&token=***`;
}
async function fetchWithTimeout(url, init, timeoutMs) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { ...init, signal: controller.signal });
  } finally {
    clearTimeout(timer);
  }
}
async function runSearchEnginePush(input) {
  const submit = input.submit === true;
  const timeoutMs = input.timeoutMs ?? 15e3;
  const allowLocalhost = Boolean(input.allowLocalhost);
  let collectedUrls = [];
  let source = "";
  if (input.sitemap && input.sitemap.trim()) {
    const target = input.sitemap.trim();
    if (/^https?:\/\//i.test(target)) {
      const res = await safeCliFetch(target, { allowLocalhost, timeoutMs });
      if (res.status !== 200) {
        throw new SafeHttpError("SITEMAP_HTTP_ERROR", `\u8BFB\u53D6\u8FDC\u7AEF sitemap \u5931\u8D25\uFF1AHTTP ${res.status} (${target})`);
      }
      collectedUrls.push(...parseSitemapXmlUrls(res.bodyText));
      source = res.finalUrl;
    } else {
      const resolved = path2.resolve(target);
      const xml = readFileSync3(resolved, "utf8");
      collectedUrls.push(...parseSitemapXmlUrls(xml));
      source = resolved;
    }
  }
  if (input.urls?.length) {
    collectedUrls.push(...input.urls);
    if (!source) source = "inline-urls";
  }
  const { urls, origin, host } = validateSameOriginUrls(collectedUrls);
  const wantIndexNow = Boolean(input.indexnow || input.indexnowKey);
  const wantBaidu = Boolean(input.baidu || input.baiduToken);
  const effectiveIndexNow = wantIndexNow || !wantBaidu;
  const effectiveBaidu = wantBaidu;
  const resolvedIndexNowKey = (input.indexnowKey ?? process.env.INDEXNOW_KEY ?? "").trim();
  const resolvedBaiduToken = (input.baiduToken ?? process.env.BAIDU_PUSH_TOKEN ?? "").trim();
  const indexnowEndpoint = input.indexnowEndpoint ?? DEFAULT_INDEXNOW_ENDPOINT;
  const baiduEndpointBase = input.baiduEndpoint ?? DEFAULT_BAIDU_PUSH_ENDPOINT;
  const keyLocation = resolvedIndexNowKey ? input.indexnowKeyLocation?.trim() || `${origin}/${resolvedIndexNowKey}.txt` : null;
  const indexnowReport = {
    enabled: effectiveIndexNow,
    mode: effectiveIndexNow ? submit ? "submit" : "dry_run" : "skipped",
    endpoint: indexnowEndpoint,
    host,
    keyLocation,
    keyConfigured: Boolean(resolvedIndexNowKey),
    submittedCount: effectiveIndexNow ? urls.length : 0
  };
  const baiduRedacted = redactBaiduPushUrl(origin, baiduEndpointBase);
  const baiduReport = {
    enabled: effectiveBaidu,
    mode: effectiveBaidu ? submit ? "submit" : "dry_run" : "skipped",
    endpointRedacted: baiduRedacted,
    site: origin,
    tokenConfigured: Boolean(resolvedBaiduToken),
    submittedCount: effectiveBaidu ? urls.length : 0
  };
  if (!submit) {
    return {
      mode: "dry_run",
      source,
      siteOrigin: origin,
      host,
      urls,
      indexnow: indexnowReport,
      baidu: baiduReport
    };
  }
  if (effectiveIndexNow) {
    if (!resolvedIndexNowKey || !keyLocation) {
      throw new SafeHttpError(
        "MISSING_INDEXNOW_KEY",
        "\u542F\u7528 IndexNow \u63A8\u9001\u9700\u8981\u63D0\u4F9B --indexnow-key \u6216\u8BBE\u7F6E\u73AF\u5883\u53D8\u91CF INDEXNOW_KEY"
      );
    }
    const payload = {
      host,
      key: resolvedIndexNowKey,
      keyLocation,
      urlList: urls
    };
    const res = await fetchWithTimeout(
      indexnowEndpoint,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json; charset=utf-8",
          "User-Agent": CLI_USER_AGENT
        },
        body: JSON.stringify(payload)
      },
      timeoutMs
    );
    if (res.status !== 200 && res.status !== 202) {
      const detail = (await res.text().catch(() => "")).slice(0, 240);
      throw new SafeHttpError("INDEXNOW_PUSH_FAILED", `IndexNow \u63A8\u9001\u5931\u8D25\uFF08HTTP ${res.status}\uFF09\uFF1A${detail}`);
    }
    indexnowReport.status = res.status;
  }
  if (effectiveBaidu) {
    if (!resolvedBaiduToken) {
      throw new SafeHttpError(
        "MISSING_BAIDU_TOKEN",
        "\u542F\u7528\u767E\u5EA6 API \u63A8\u9001\u9700\u8981\u63D0\u4F9B --baidu-token \u6216\u8BBE\u7F6E\u73AF\u5883\u53D8\u91CF BAIDU_PUSH_TOKEN"
      );
    }
    const endpoint = buildBaiduPushUrl(origin, resolvedBaiduToken, baiduEndpointBase);
    const res = await fetchWithTimeout(
      endpoint,
      {
        method: "POST",
        headers: {
          "Content-Type": "text/plain",
          "User-Agent": CLI_USER_AGENT
        },
        body: `${urls.join("\n")}
`
      },
      timeoutMs
    );
    const text = await res.text().catch(() => "");
    if (res.status !== 200) {
      throw new SafeHttpError(
        "BAIDU_PUSH_FAILED",
        `\u767E\u5EA6 API \u63A8\u9001\u5931\u8D25\uFF08HTTP ${res.status}\uFF0C${baiduRedacted}\uFF09\uFF1A${text.slice(0, 240)}`
      );
    }
    let parsed;
    try {
      parsed = JSON.parse(text);
    } catch {
      throw new SafeHttpError("BAIDU_PUSH_FAILED", `\u767E\u5EA6 API \u8FD4\u56DE\u975E JSON \u54CD\u5E94\uFF08${baiduRedacted}\uFF09`);
    }
    const successCount = Number(parsed.success ?? 0);
    const notSameSite = parsed.not_same_site ?? [];
    const notValid = parsed.not_valid ?? [];
    if (notSameSite.length > 0 || notValid.length > 0 || successCount !== urls.length) {
      throw new SafeHttpError(
        "BAIDU_PUSH_INCOMPLETE",
        `\u767E\u5EA6 API \u63A8\u9001\u672A\u5168\u90E8\u6210\u529F\uFF08${baiduRedacted}\uFF09\uFF1Asuccess=${successCount}/${urls.length}\uFF0Cnot_same_site=${notSameSite.length}\uFF0Cnot_valid=${notValid.length}\uFF0Cremain=${parsed.remain ?? "unknown"}`
      );
    }
    baiduReport.status = res.status;
    baiduReport.success = successCount;
    baiduReport.remain = typeof parsed.remain === "number" ? parsed.remain : null;
  }
  return {
    mode: "submit",
    source,
    siteOrigin: origin,
    host,
    urls,
    indexnow: indexnowReport,
    baidu: baiduReport
  };
}
function formatSearchPushText(report) {
  const lines = [
    `KeyGEO \u591A\u5F15\u64CE\u4E3B\u52A8\u63A8\u9001\u62A5\u544A\uFF08${report.mode === "submit" ? "\u5DF2\u6267\u884C\u63A8\u9001" : "Dry-Run \u9884\u89C8\uFF0C\u672A\u53D1\u5916\u90E8\u8BF7\u6C42"}\uFF09`,
    `\u7AD9\u70B9\uFF1A${report.siteOrigin} \xB7 \u6765\u6E90\uFF1A${report.source} \xB7 \u89C4\u8303\u94FE\u63A5\uFF1A${report.urls.length} \u6761`,
    ""
  ];
  if (report.indexnow.enabled) {
    lines.push(
      `\u3010IndexNow\uFF08Bing / ChatGPT Search / Yandex\uFF09\u3011${report.indexnow.mode === "submit" ? `\u2713 HTTP ${report.indexnow.status}\uFF0C\u5DF2\u63A8\u9001 ${report.indexnow.submittedCount} \u6761` : `\xB7 \u9884\u89C8\u5C31\u7EEA\uFF08${report.indexnow.submittedCount} \u6761\uFF0Ckey \u5DF2\u914D\u7F6E\uFF1A${report.indexnow.keyConfigured ? "\u662F" : "\u5426"}\uFF0C\u52A0 --submit \u6B63\u5F0F\u63A8\u9001\uFF09`}`
    );
  }
  if (report.baidu.enabled) {
    lines.push(
      `\u3010\u767E\u5EA6\u666E\u901A\u6536\u5F55 API\uFF08\u6587\u5FC3\u751F\u6001\uFF09\u3011${report.baidu.mode === "submit" ? `\u2713 HTTP ${report.baidu.status}\uFF0C\u6210\u529F ${report.baidu.success}/${report.baidu.submittedCount} \u6761\uFF0C\u4ECA\u65E5\u4F59\u91CF ${report.baidu.remain ?? "\u672A\u77E5"}` : `\xB7 \u9884\u89C8\u5C31\u7EEA\uFF08${report.baidu.submittedCount} \u6761\uFF0Ctoken \u5DF2\u914D\u7F6E\uFF1A${report.baidu.tokenConfigured ? "\u662F" : "\u5426"}\uFF0C\u63A5\u53E3 ${report.baidu.endpointRedacted}\uFF0C\u52A0 --submit \u6B63\u5F0F\u63A8\u9001\uFF09`}`
    );
  }
  lines.push("");
  lines.push("\u2014 \u7531\u9752\u79BE\u521B\u60F3 KeyGEO\uFF08\u4E0A\u6D77\u9752\u79BE\u521B\u60F3\u79D1\u6280\u6709\u9650\u516C\u53F8\uFF09\u5F00\u6E90 \xB7 https://www.keygeo.cn");
  return lines.join("\n");
}

// src/website-audit.ts
import { existsSync as existsSync2, readFileSync as readFileSync4 } from "node:fs";
import path3 from "node:path";

// ../../apps/web/lib/key-social-hub/geo/source-access-challenge.ts
function isSourceAccessChallenge(value) {
  const lower = value.slice(0, 1e5).toLowerCase();
  const sliderVerification = /access verification/.test(lower) && /please slide to (?:verify|complete the verification)/.test(lower);
  return sliderVerification || ["\u8BBF\u95EE\u9A8C\u8BC1", "\u6ED1\u52A8\u9A8C\u8BC1", "\u8BF7\u5B8C\u6210\u5B89\u5168\u9A8C\u8BC1", "\u8BF7\u8F93\u5165\u9A8C\u8BC1\u7801", "verify you are human", "checking your browser", "aliyun_waf", "aliyunwaf", "challenge-platform"].some((marker) => lower.includes(marker));
}

// ../../apps/web/lib/key-social-hub/geo/website-check/collect.ts
import { connect as connectTls } from "node:tls";

// ../../node_modules/fast-xml-parser/src/util.js
var nameStartChar = ":A-Za-z_\\u00C0-\\u00D6\\u00D8-\\u00F6\\u00F8-\\u02FF\\u0370-\\u037D\\u037F-\\u1FFF\\u200C-\\u200D\\u2070-\\u218F\\u2C00-\\u2FEF\\u3001-\\uD7FF\\uF900-\\uFDCF\\uFDF0-\\uFFFD";
var nameChar = nameStartChar + "\\-.\\d\\u00B7\\u0300-\\u036F\\u203F-\\u2040";
var nameRegexp = "[" + nameStartChar + "][" + nameChar + "]*";
var regexName = new RegExp("^" + nameRegexp + "$");
function getAllMatches(string, regex) {
  const matches = [];
  let match = regex.exec(string);
  while (match) {
    const allmatches = [];
    allmatches.startIndex = regex.lastIndex - match[0].length;
    const len = match.length;
    for (let index = 0; index < len; index++) {
      allmatches.push(match[index]);
    }
    matches.push(allmatches);
    match = regex.exec(string);
  }
  return matches;
}
var isName = function(string) {
  const match = regexName.exec(string);
  return !(match === null || typeof match === "undefined");
};
function isExist(v) {
  return typeof v !== "undefined";
}
var DANGEROUS_PROPERTY_NAMES = [
  // '__proto__',
  // 'constructor',
  // 'prototype',
  "hasOwnProperty",
  "toString",
  "valueOf",
  "__defineGetter__",
  "__defineSetter__",
  "__lookupGetter__",
  "__lookupSetter__"
];
var criticalProperties = ["__proto__", "constructor", "prototype"];

// ../../node_modules/fast-xml-parser/src/validator.js
var defaultOptions = {
  allowBooleanAttributes: false,
  //A tag can have attributes without any value
  unpairedTags: []
};
function validate(xmlData, options) {
  options = Object.assign({}, defaultOptions, options);
  const tags = [];
  let tagFound = false;
  let reachedRoot = false;
  if (xmlData[0] === "\uFEFF") {
    xmlData = xmlData.substr(1);
  }
  for (let i = 0; i < xmlData.length; i++) {
    if (xmlData[i] === "<" && xmlData[i + 1] === "?") {
      i += 2;
      i = readPI(xmlData, i);
      if (i.err) return i;
    } else if (xmlData[i] === "<") {
      let tagStartPos = i;
      i++;
      if (xmlData[i] === "!") {
        i = readCommentAndCDATA(xmlData, i);
        continue;
      } else {
        let closingTag = false;
        if (xmlData[i] === "/") {
          closingTag = true;
          i++;
        }
        let tagName = "";
        for (; i < xmlData.length && xmlData[i] !== ">" && xmlData[i] !== " " && xmlData[i] !== "	" && xmlData[i] !== "\n" && xmlData[i] !== "\r"; i++) {
          tagName += xmlData[i];
        }
        tagName = tagName.trim();
        if (tagName[tagName.length - 1] === "/") {
          tagName = tagName.substring(0, tagName.length - 1);
          i--;
        }
        if (!validateTagName(tagName)) {
          let msg;
          if (tagName.trim().length === 0) {
            msg = "Invalid space after '<'.";
          } else {
            msg = "Tag '" + tagName + "' is an invalid name.";
          }
          return getErrorObject("InvalidTag", msg, getLineNumberForPosition(xmlData, i));
        }
        const result2 = readAttributeStr(xmlData, i);
        if (result2 === false) {
          return getErrorObject("InvalidAttr", "Attributes for '" + tagName + "' have open quote.", getLineNumberForPosition(xmlData, i));
        }
        let attrStr = result2.value;
        i = result2.index;
        if (attrStr[attrStr.length - 1] === "/") {
          const attrStrStart = i - attrStr.length;
          attrStr = attrStr.substring(0, attrStr.length - 1);
          const isValid = validateAttributeString(attrStr, options);
          if (isValid === true) {
            tagFound = true;
          } else {
            return getErrorObject(isValid.err.code, isValid.err.msg, getLineNumberForPosition(xmlData, attrStrStart + isValid.err.line));
          }
        } else if (closingTag) {
          if (!result2.tagClosed) {
            return getErrorObject("InvalidTag", "Closing tag '" + tagName + "' doesn't have proper closing.", getLineNumberForPosition(xmlData, i));
          } else if (attrStr.trim().length > 0) {
            return getErrorObject("InvalidTag", "Closing tag '" + tagName + "' can't have attributes or invalid starting.", getLineNumberForPosition(xmlData, tagStartPos));
          } else if (tags.length === 0) {
            return getErrorObject("InvalidTag", "Closing tag '" + tagName + "' has not been opened.", getLineNumberForPosition(xmlData, tagStartPos));
          } else {
            const otg = tags.pop();
            if (tagName !== otg.tagName) {
              let openPos = getLineNumberForPosition(xmlData, otg.tagStartPos);
              return getErrorObject(
                "InvalidTag",
                "Expected closing tag '" + otg.tagName + "' (opened in line " + openPos.line + ", col " + openPos.col + ") instead of closing tag '" + tagName + "'.",
                getLineNumberForPosition(xmlData, tagStartPos)
              );
            }
            if (tags.length == 0) {
              reachedRoot = true;
            }
          }
        } else {
          const isValid = validateAttributeString(attrStr, options);
          if (isValid !== true) {
            return getErrorObject(isValid.err.code, isValid.err.msg, getLineNumberForPosition(xmlData, i - attrStr.length + isValid.err.line));
          }
          if (reachedRoot === true) {
            return getErrorObject("InvalidXml", "Multiple possible root nodes found.", getLineNumberForPosition(xmlData, i));
          } else if (options.unpairedTags.indexOf(tagName) !== -1) {
          } else {
            tags.push({ tagName, tagStartPos });
          }
          tagFound = true;
        }
        for (i++; i < xmlData.length; i++) {
          if (xmlData[i] === "<") {
            if (xmlData[i + 1] === "!") {
              i++;
              i = readCommentAndCDATA(xmlData, i);
              continue;
            } else if (xmlData[i + 1] === "?") {
              i = readPI(xmlData, ++i);
              if (i.err) return i;
            } else {
              break;
            }
          } else if (xmlData[i] === "&") {
            const afterAmp = validateAmpersand(xmlData, i);
            if (afterAmp == -1)
              return getErrorObject("InvalidChar", "char '&' is not expected.", getLineNumberForPosition(xmlData, i));
            i = afterAmp;
          } else {
            if (reachedRoot === true && !isWhiteSpace(xmlData[i])) {
              return getErrorObject("InvalidXml", "Extra text at the end", getLineNumberForPosition(xmlData, i));
            }
          }
        }
        if (xmlData[i] === "<") {
          i--;
        }
      }
    } else {
      if (isWhiteSpace(xmlData[i])) {
        continue;
      }
      return getErrorObject("InvalidChar", "char '" + xmlData[i] + "' is not expected.", getLineNumberForPosition(xmlData, i));
    }
  }
  if (!tagFound) {
    return getErrorObject("InvalidXml", "Start tag expected.", 1);
  } else if (tags.length == 1) {
    return getErrorObject("InvalidTag", "Unclosed tag '" + tags[0].tagName + "'.", getLineNumberForPosition(xmlData, tags[0].tagStartPos));
  } else if (tags.length > 0) {
    return getErrorObject("InvalidXml", "Invalid '" + JSON.stringify(tags.map((t) => t.tagName), null, 4).replace(/\r?\n/g, "") + "' found.", { line: 1, col: 1 });
  }
  return true;
}
function isWhiteSpace(char) {
  return char === " " || char === "	" || char === "\n" || char === "\r";
}
function readPI(xmlData, i) {
  const start = i;
  for (; i < xmlData.length; i++) {
    if (xmlData[i] == "?" || xmlData[i] == " ") {
      const tagname = xmlData.substr(start, i - start);
      if (i > 5 && tagname === "xml") {
        return getErrorObject("InvalidXml", "XML declaration allowed only at the start of the document.", getLineNumberForPosition(xmlData, i));
      } else if (xmlData[i] == "?" && xmlData[i + 1] == ">") {
        i++;
        break;
      } else {
        continue;
      }
    }
  }
  return i;
}
function readCommentAndCDATA(xmlData, i) {
  if (xmlData.length > i + 5 && xmlData[i + 1] === "-" && xmlData[i + 2] === "-") {
    for (i += 3; i < xmlData.length; i++) {
      if (xmlData[i] === "-" && xmlData[i + 1] === "-" && xmlData[i + 2] === ">") {
        i += 2;
        break;
      }
    }
  } else if (xmlData.length > i + 8 && xmlData[i + 1] === "D" && xmlData[i + 2] === "O" && xmlData[i + 3] === "C" && xmlData[i + 4] === "T" && xmlData[i + 5] === "Y" && xmlData[i + 6] === "P" && xmlData[i + 7] === "E") {
    let angleBracketsCount = 1;
    for (i += 8; i < xmlData.length; i++) {
      if (xmlData[i] === "<") {
        angleBracketsCount++;
      } else if (xmlData[i] === ">") {
        angleBracketsCount--;
        if (angleBracketsCount === 0) {
          break;
        }
      }
    }
  } else if (xmlData.length > i + 9 && xmlData[i + 1] === "[" && xmlData[i + 2] === "C" && xmlData[i + 3] === "D" && xmlData[i + 4] === "A" && xmlData[i + 5] === "T" && xmlData[i + 6] === "A" && xmlData[i + 7] === "[") {
    for (i += 8; i < xmlData.length; i++) {
      if (xmlData[i] === "]" && xmlData[i + 1] === "]" && xmlData[i + 2] === ">") {
        i += 2;
        break;
      }
    }
  }
  return i;
}
var doubleQuote = '"';
var singleQuote = "'";
function readAttributeStr(xmlData, i) {
  let attrStr = "";
  let startChar = "";
  let tagClosed = false;
  for (; i < xmlData.length; i++) {
    if (xmlData[i] === doubleQuote || xmlData[i] === singleQuote) {
      if (startChar === "") {
        startChar = xmlData[i];
      } else if (startChar !== xmlData[i]) {
      } else {
        startChar = "";
      }
    } else if (xmlData[i] === ">") {
      if (startChar === "") {
        tagClosed = true;
        break;
      }
    }
    attrStr += xmlData[i];
  }
  if (startChar !== "") {
    return false;
  }
  return {
    value: attrStr,
    index: i,
    tagClosed
  };
}
var validAttrStrRegxp = new RegExp(`(\\s*)([^\\s=]+)(\\s*=)?(\\s*(['"])(([\\s\\S])*?)\\5)?`, "g");
function validateAttributeString(attrStr, options) {
  const matches = getAllMatches(attrStr, validAttrStrRegxp);
  const attrNames = {};
  for (let i = 0; i < matches.length; i++) {
    if (matches[i][1].length === 0) {
      return getErrorObject("InvalidAttr", "Attribute '" + matches[i][2] + "' has no space in starting.", getPositionFromMatch(matches[i]));
    } else if (matches[i][3] !== void 0 && matches[i][4] === void 0) {
      return getErrorObject("InvalidAttr", "Attribute '" + matches[i][2] + "' is without value.", getPositionFromMatch(matches[i]));
    } else if (matches[i][3] === void 0 && !options.allowBooleanAttributes) {
      return getErrorObject("InvalidAttr", "boolean attribute '" + matches[i][2] + "' is not allowed.", getPositionFromMatch(matches[i]));
    }
    const attrName = matches[i][2];
    if (!validateAttrName(attrName)) {
      return getErrorObject("InvalidAttr", "Attribute '" + attrName + "' is an invalid name.", getPositionFromMatch(matches[i]));
    }
    if (!Object.prototype.hasOwnProperty.call(attrNames, attrName)) {
      attrNames[attrName] = 1;
    } else {
      return getErrorObject("InvalidAttr", "Attribute '" + attrName + "' is repeated.", getPositionFromMatch(matches[i]));
    }
  }
  return true;
}
function validateNumberAmpersand(xmlData, i) {
  let re = /\d/;
  if (xmlData[i] === "x") {
    i++;
    re = /[\da-fA-F]/;
  }
  for (; i < xmlData.length; i++) {
    if (xmlData[i] === ";")
      return i;
    if (!xmlData[i].match(re))
      break;
  }
  return -1;
}
function validateAmpersand(xmlData, i) {
  i++;
  if (xmlData[i] === ";")
    return -1;
  if (xmlData[i] === "#") {
    i++;
    return validateNumberAmpersand(xmlData, i);
  }
  let count = 0;
  for (; i < xmlData.length; i++, count++) {
    if (xmlData[i].match(/\w/) && count < 20)
      continue;
    if (xmlData[i] === ";")
      break;
    return -1;
  }
  return i;
}
function getErrorObject(code, message, lineNumber) {
  return {
    err: {
      code,
      msg: message,
      line: lineNumber.line || lineNumber,
      col: lineNumber.col
    }
  };
}
function validateAttrName(attrName) {
  return isName(attrName);
}
function validateTagName(tagname) {
  return isName(tagname);
}
function getLineNumberForPosition(xmlData, index) {
  const lines = xmlData.substring(0, index).split(/\r?\n/);
  return {
    line: lines.length,
    // column number is last line's length + 1, because column numbering starts at 1:
    col: lines[lines.length - 1].length + 1
  };
}
function getPositionFromMatch(match) {
  return match.startIndex + match[1].length;
}

// ../../node_modules/@nodable/entities/src/entities.js
var BASIC_LATIN = {
  amp: "&",
  AMP: "&",
  lt: "<",
  LT: "<",
  gt: ">",
  GT: ">",
  quot: '"',
  QUOT: '"',
  apos: "'",
  lsquo: "\u2018",
  rsquo: "\u2019",
  ldquo: "\u201C",
  rdquo: "\u201D",
  lsquor: "\u201A",
  rsquor: "\u2019",
  ldquor: "\u201E",
  bdquo: "\u201E",
  comma: ",",
  period: ".",
  colon: ":",
  semi: ";",
  excl: "!",
  quest: "?",
  num: "#",
  dollar: "$",
  percent: "%",
  ast: "*",
  commat: "@",
  lowbar: "_",
  verbar: "|",
  vert: "|",
  sol: "/",
  bsol: "\\",
  lbrace: "{",
  rbrace: "}",
  lbrack: "[",
  rbrack: "]",
  lpar: "(",
  rpar: ")",
  nbsp: "\xA0",
  iexcl: "\xA1",
  cent: "\xA2",
  pound: "\xA3",
  curren: "\xA4",
  yen: "\xA5",
  brvbar: "\xA6",
  sect: "\xA7",
  uml: "\xA8",
  copy: "\xA9",
  COPY: "\xA9",
  ordf: "\xAA",
  laquo: "\xAB",
  not: "\xAC",
  shy: "\xAD",
  reg: "\xAE",
  REG: "\xAE",
  macr: "\xAF",
  deg: "\xB0",
  plusmn: "\xB1",
  sup2: "\xB2",
  sup3: "\xB3",
  acute: "\xB4",
  micro: "\xB5",
  para: "\xB6",
  middot: "\xB7",
  cedil: "\xB8",
  sup1: "\xB9",
  ordm: "\xBA",
  raquo: "\xBB",
  frac14: "\xBC",
  frac12: "\xBD",
  half: "\xBD",
  frac34: "\xBE",
  iquest: "\xBF",
  times: "\xD7",
  div: "\xF7",
  divide: "\xF7"
};
var LATIN_ACCENTS = {
  Agrave: "\xC0",
  agrave: "\xE0",
  Aacute: "\xC1",
  aacute: "\xE1",
  Acirc: "\xC2",
  acirc: "\xE2",
  Atilde: "\xC3",
  atilde: "\xE3",
  Auml: "\xC4",
  auml: "\xE4",
  Aring: "\xC5",
  aring: "\xE5",
  AElig: "\xC6",
  aelig: "\xE6",
  Ccedil: "\xC7",
  ccedil: "\xE7",
  Egrave: "\xC8",
  egrave: "\xE8",
  Eacute: "\xC9",
  eacute: "\xE9",
  Ecirc: "\xCA",
  ecirc: "\xEA",
  Euml: "\xCB",
  euml: "\xEB",
  Igrave: "\xCC",
  igrave: "\xEC",
  Iacute: "\xCD",
  iacute: "\xED",
  Icirc: "\xCE",
  icirc: "\xEE",
  Iuml: "\xCF",
  iuml: "\xEF",
  ETH: "\xD0",
  eth: "\xF0",
  Ntilde: "\xD1",
  ntilde: "\xF1",
  Ograve: "\xD2",
  ograve: "\xF2",
  Oacute: "\xD3",
  oacute: "\xF3",
  Ocirc: "\xD4",
  ocirc: "\xF4",
  Otilde: "\xD5",
  otilde: "\xF5",
  Ouml: "\xD6",
  ouml: "\xF6",
  Oslash: "\xD8",
  oslash: "\xF8",
  Ugrave: "\xD9",
  ugrave: "\xF9",
  Uacute: "\xDA",
  uacute: "\xFA",
  Ucirc: "\xDB",
  ucirc: "\xFB",
  Uuml: "\xDC",
  uuml: "\xFC",
  Yacute: "\xDD",
  yacute: "\xFD",
  THORN: "\xDE",
  thorn: "\xFE",
  szlig: "\xDF",
  yuml: "\xFF",
  Yuml: "\u0178"
};
var LATIN_EXTENDED = {
  Amacr: "\u0100",
  amacr: "\u0101",
  Abreve: "\u0102",
  abreve: "\u0103",
  Aogon: "\u0104",
  aogon: "\u0105",
  Cacute: "\u0106",
  cacute: "\u0107",
  Ccirc: "\u0108",
  ccirc: "\u0109",
  Cdot: "\u010A",
  cdot: "\u010B",
  Ccaron: "\u010C",
  ccaron: "\u010D",
  Dcaron: "\u010E",
  dcaron: "\u010F",
  Dstrok: "\u0110",
  dstrok: "\u0111",
  Emacr: "\u0112",
  emacr: "\u0113",
  Ecaron: "\u011A",
  ecaron: "\u011B",
  Edot: "\u0116",
  edot: "\u0117",
  Eogon: "\u0118",
  eogon: "\u0119",
  Gcirc: "\u011C",
  gcirc: "\u011D",
  Gbreve: "\u011E",
  gbreve: "\u011F",
  Gdot: "\u0120",
  gdot: "\u0121",
  Gcedil: "\u0122",
  Hcirc: "\u0124",
  hcirc: "\u0125",
  Hstrok: "\u0126",
  hstrok: "\u0127",
  Itilde: "\u0128",
  itilde: "\u0129",
  Imacr: "\u012A",
  imacr: "\u012B",
  Iogon: "\u012E",
  iogon: "\u012F",
  Idot: "\u0130",
  IJlig: "\u0132",
  ijlig: "\u0133",
  Jcirc: "\u0134",
  jcirc: "\u0135",
  Kcedil: "\u0136",
  kcedil: "\u0137",
  kgreen: "\u0138",
  Lacute: "\u0139",
  lacute: "\u013A",
  Lcedil: "\u013B",
  lcedil: "\u013C",
  Lcaron: "\u013D",
  lcaron: "\u013E",
  Lmidot: "\u013F",
  lmidot: "\u0140",
  Lstrok: "\u0141",
  lstrok: "\u0142",
  Nacute: "\u0143",
  nacute: "\u0144",
  Ncaron: "\u0147",
  ncaron: "\u0148",
  Ncedil: "\u0145",
  ncedil: "\u0146",
  ENG: "\u014A",
  eng: "\u014B",
  Omacr: "\u014C",
  omacr: "\u014D",
  Odblac: "\u0150",
  odblac: "\u0151",
  OElig: "\u0152",
  oelig: "\u0153",
  Racute: "\u0154",
  racute: "\u0155",
  Rcaron: "\u0158",
  rcaron: "\u0159",
  Rcedil: "\u0156",
  rcedil: "\u0157",
  Sacute: "\u015A",
  sacute: "\u015B",
  Scirc: "\u015C",
  scirc: "\u015D",
  Scedil: "\u015E",
  scedil: "\u015F",
  Scaron: "\u0160",
  scaron: "\u0161",
  Tcedil: "\u0162",
  tcedil: "\u0163",
  Tcaron: "\u0164",
  tcaron: "\u0165",
  Tstrok: "\u0166",
  tstrok: "\u0167",
  Utilde: "\u0168",
  utilde: "\u0169",
  Umacr: "\u016A",
  umacr: "\u016B",
  Ubreve: "\u016C",
  ubreve: "\u016D",
  Uring: "\u016E",
  uring: "\u016F",
  Udblac: "\u0170",
  udblac: "\u0171",
  Uogon: "\u0172",
  uogon: "\u0173",
  Wcirc: "\u0174",
  wcirc: "\u0175",
  Ycirc: "\u0176",
  ycirc: "\u0177",
  Zacute: "\u0179",
  zacute: "\u017A",
  Zdot: "\u017B",
  zdot: "\u017C",
  Zcaron: "\u017D",
  zcaron: "\u017E"
};
var GREEK = {
  Alpha: "\u0391",
  alpha: "\u03B1",
  Beta: "\u0392",
  beta: "\u03B2",
  Gamma: "\u0393",
  gamma: "\u03B3",
  Delta: "\u0394",
  delta: "\u03B4",
  Epsilon: "\u0395",
  epsilon: "\u03B5",
  epsiv: "\u03F5",
  varepsilon: "\u03F5",
  Zeta: "\u0396",
  zeta: "\u03B6",
  Eta: "\u0397",
  eta: "\u03B7",
  Theta: "\u0398",
  theta: "\u03B8",
  thetasym: "\u03D1",
  vartheta: "\u03D1",
  Iota: "\u0399",
  iota: "\u03B9",
  Kappa: "\u039A",
  kappa: "\u03BA",
  kappav: "\u03F0",
  varkappa: "\u03F0",
  Lambda: "\u039B",
  lambda: "\u03BB",
  Mu: "\u039C",
  mu: "\u03BC",
  Nu: "\u039D",
  nu: "\u03BD",
  Xi: "\u039E",
  xi: "\u03BE",
  Omicron: "\u039F",
  omicron: "\u03BF",
  Pi: "\u03A0",
  pi: "\u03C0",
  piv: "\u03D6",
  varpi: "\u03D6",
  Rho: "\u03A1",
  rho: "\u03C1",
  rhov: "\u03F1",
  varrho: "\u03F1",
  Sigma: "\u03A3",
  sigma: "\u03C3",
  sigmaf: "\u03C2",
  sigmav: "\u03C2",
  varsigma: "\u03C2",
  Tau: "\u03A4",
  tau: "\u03C4",
  Upsilon: "\u03A5",
  upsilon: "\u03C5",
  upsi: "\u03C5",
  Upsi: "\u03D2",
  upsih: "\u03D2",
  Phi: "\u03A6",
  phi: "\u03C6",
  phiv: "\u03D5",
  varphi: "\u03D5",
  Chi: "\u03A7",
  chi: "\u03C7",
  Psi: "\u03A8",
  psi: "\u03C8",
  Omega: "\u03A9",
  omega: "\u03C9",
  ohm: "\u03A9",
  Gammad: "\u03DC",
  gammad: "\u03DD",
  digamma: "\u03DD"
};
var CYRILLIC = {
  Afr: "\u{1D504}",
  afr: "\u{1D51E}",
  Acy: "\u0410",
  acy: "\u0430",
  Bcy: "\u0411",
  bcy: "\u0431",
  Vcy: "\u0412",
  vcy: "\u0432",
  Gcy: "\u0413",
  gcy: "\u0433",
  Dcy: "\u0414",
  dcy: "\u0434",
  IEcy: "\u0415",
  iecy: "\u0435",
  IOcy: "\u0401",
  iocy: "\u0451",
  ZHcy: "\u0416",
  zhcy: "\u0436",
  Zcy: "\u0417",
  zcy: "\u0437",
  Icy: "\u0418",
  icy: "\u0438",
  Jcy: "\u0419",
  jcy: "\u0439",
  Kcy: "\u041A",
  kcy: "\u043A",
  Lcy: "\u041B",
  lcy: "\u043B",
  Mcy: "\u041C",
  mcy: "\u043C",
  Ncy: "\u041D",
  ncy: "\u043D",
  Ocy: "\u041E",
  ocy: "\u043E",
  Pcy: "\u041F",
  pcy: "\u043F",
  Rcy: "\u0420",
  rcy: "\u0440",
  Scy: "\u0421",
  scy: "\u0441",
  Tcy: "\u0422",
  tcy: "\u0442",
  Ucy: "\u0423",
  ucy: "\u0443",
  Fcy: "\u0424",
  fcy: "\u0444",
  KHcy: "\u0425",
  khcy: "\u0445",
  TScy: "\u0426",
  tscy: "\u0446",
  CHcy: "\u0427",
  chcy: "\u0447",
  SHcy: "\u0428",
  shcy: "\u0448",
  SHCHcy: "\u0429",
  shchcy: "\u0449",
  HARDcy: "\u042A",
  hardcy: "\u044A",
  Ycy: "\u042B",
  ycy: "\u044B",
  SOFTcy: "\u042C",
  softcy: "\u044C",
  Ecy: "\u042D",
  ecy: "\u044D",
  YUcy: "\u042E",
  yucy: "\u044E",
  YAcy: "\u042F",
  yacy: "\u044F",
  DJcy: "\u0402",
  djcy: "\u0452",
  GJcy: "\u0403",
  gjcy: "\u0453",
  Jukcy: "\u0404",
  jukcy: "\u0454",
  DScy: "\u0405",
  dscy: "\u0455",
  Iukcy: "\u0406",
  iukcy: "\u0456",
  YIcy: "\u0407",
  yicy: "\u0457",
  Jsercy: "\u0408",
  jsercy: "\u0458",
  LJcy: "\u0409",
  ljcy: "\u0459",
  NJcy: "\u040A",
  njcy: "\u045A",
  TSHcy: "\u040B",
  tshcy: "\u045B",
  KJcy: "\u040C",
  kjcy: "\u045C",
  Ubrcy: "\u040E",
  ubrcy: "\u045E",
  DZcy: "\u040F",
  dzcy: "\u045F"
};
var MATH = {
  plus: "+",
  pm: "\xB1",
  times: "\xD7",
  div: "\xF7",
  divide: "\xF7",
  sdot: "\u22C5",
  star: "\u2606",
  starf: "\u2605",
  bigstar: "\u2605",
  lowast: "\u2217",
  ast: "*",
  midast: "*",
  compfn: "\u2218",
  smallcircle: "\u2218",
  bullet: "\u2022",
  bull: "\u2022",
  nbsp: "\xA0",
  hellip: "\u2026",
  mldr: "\u2026",
  prime: "\u2032",
  Prime: "\u2033",
  tprime: "\u2034",
  bprime: "\u2035",
  backprime: "\u2035",
  minus: "\u2212",
  minusd: "\u2238",
  dotminus: "\u2238",
  plusdo: "\u2214",
  dotplus: "\u2214",
  plusmn: "\xB1",
  minusplus: "\u2213",
  mnplus: "\u2213",
  mp: "\u2213",
  setminus: "\u2216",
  smallsetminus: "\u2216",
  Backslash: "\u2216",
  setmn: "\u2216",
  ssetmn: "\u2216",
  lowbar: "_",
  verbar: "|",
  vert: "|",
  VerticalLine: "|",
  colon: ":",
  Colon: "\u2237",
  Proportion: "\u2237",
  ratio: "\u2236",
  equals: "=",
  ne: "\u2260",
  nequiv: "\u2262",
  equiv: "\u2261",
  Congruent: "\u2261",
  sim: "\u223C",
  thicksim: "\u223C",
  thksim: "\u223C",
  sime: "\u2243",
  simeq: "\u2243",
  TildeEqual: "\u2243",
  asymp: "\u2248",
  approx: "\u2248",
  thickapprox: "\u2248",
  thkap: "\u2248",
  TildeTilde: "\u2248",
  ncong: "\u2247",
  cong: "\u2245",
  TildeFullEqual: "\u2245",
  asympeq: "\u224D",
  CupCap: "\u224D",
  bump: "\u224E",
  Bumpeq: "\u224E",
  HumpDownHump: "\u224E",
  bumpe: "\u224F",
  bumpeq: "\u224F",
  HumpEqual: "\u224F",
  le: "\u2264",
  LessEqual: "\u2264",
  ge: "\u2265",
  GreaterEqual: "\u2265",
  lesseqgtr: "\u22DA",
  lesseqqgtr: "\u2A8B",
  greater: ">",
  less: "<"
};
var MATH_ADVANCED = {
  alefsym: "\u2135",
  aleph: "\u2135",
  beth: "\u2136",
  gimel: "\u2137",
  daleth: "\u2138",
  forall: "\u2200",
  ForAll: "\u2200",
  part: "\u2202",
  PartialD: "\u2202",
  exist: "\u2203",
  Exists: "\u2203",
  nexist: "\u2204",
  nexists: "\u2204",
  empty: "\u2205",
  emptyset: "\u2205",
  emptyv: "\u2205",
  varnothing: "\u2205",
  nabla: "\u2207",
  Del: "\u2207",
  isin: "\u2208",
  isinv: "\u2208",
  in: "\u2208",
  Element: "\u2208",
  notin: "\u2209",
  notinva: "\u2209",
  ni: "\u220B",
  niv: "\u220B",
  SuchThat: "\u220B",
  ReverseElement: "\u220B",
  notni: "\u220C",
  notniva: "\u220C",
  prod: "\u220F",
  Product: "\u220F",
  coprod: "\u2210",
  Coproduct: "\u2210",
  sum: "\u2211",
  Sum: "\u2211",
  minus: "\u2212",
  mp: "\u2213",
  plusdo: "\u2214",
  dotplus: "\u2214",
  setminus: "\u2216",
  lowast: "\u2217",
  radic: "\u221A",
  Sqrt: "\u221A",
  prop: "\u221D",
  propto: "\u221D",
  Proportional: "\u221D",
  varpropto: "\u221D",
  infin: "\u221E",
  infintie: "\u29DD",
  ang: "\u2220",
  angle: "\u2220",
  angmsd: "\u2221",
  measuredangle: "\u2221",
  angsph: "\u2222",
  mid: "\u2223",
  VerticalBar: "\u2223",
  nmid: "\u2224",
  nsmid: "\u2224",
  npar: "\u2226",
  parallel: "\u2225",
  spar: "\u2225",
  nparallel: "\u2226",
  nspar: "\u2226",
  and: "\u2227",
  wedge: "\u2227",
  or: "\u2228",
  vee: "\u2228",
  cap: "\u2229",
  cup: "\u222A",
  int: "\u222B",
  Integral: "\u222B",
  conint: "\u222E",
  ContourIntegral: "\u222E",
  Conint: "\u222F",
  DoubleContourIntegral: "\u222F",
  Cconint: "\u2230",
  there4: "\u2234",
  therefore: "\u2234",
  Therefore: "\u2234",
  becaus: "\u2235",
  because: "\u2235",
  Because: "\u2235",
  ratio: "\u2236",
  Proportion: "\u2237",
  minusd: "\u2238",
  dotminus: "\u2238",
  mDDot: "\u223A",
  homtht: "\u223B",
  sim: "\u223C",
  bsimg: "\u223D",
  backsim: "\u223D",
  ac: "\u223E",
  mstpos: "\u223E",
  acd: "\u223F",
  VerticalTilde: "\u2240",
  wr: "\u2240",
  wreath: "\u2240",
  nsime: "\u2244",
  nsimeq: "\u2244",
  ncong: "\u2247",
  simne: "\u2246",
  ncongdot: "\u2A6D\u0338",
  ngsim: "\u2275",
  nsim: "\u2241",
  napprox: "\u2249",
  nap: "\u2249",
  ngeq: "\u2271",
  nge: "\u2271",
  nleq: "\u2270",
  nle: "\u2270",
  ngtr: "\u226F",
  ngt: "\u226F",
  nless: "\u226E",
  nlt: "\u226E",
  nprec: "\u2280",
  npr: "\u2280",
  nsucc: "\u2281",
  nsc: "\u2281"
};
var ARROWS = {
  larr: "\u2190",
  leftarrow: "\u2190",
  LeftArrow: "\u2190",
  uarr: "\u2191",
  uparrow: "\u2191",
  UpArrow: "\u2191",
  rarr: "\u2192",
  rightarrow: "\u2192",
  RightArrow: "\u2192",
  darr: "\u2193",
  downarrow: "\u2193",
  DownArrow: "\u2193",
  harr: "\u2194",
  leftrightarrow: "\u2194",
  LeftRightArrow: "\u2194",
  varr: "\u2195",
  updownarrow: "\u2195",
  UpDownArrow: "\u2195",
  nwarr: "\u2196",
  nwarrow: "\u2196",
  UpperLeftArrow: "\u2196",
  nearr: "\u2197",
  nearrow: "\u2197",
  UpperRightArrow: "\u2197",
  searr: "\u2198",
  searrow: "\u2198",
  LowerRightArrow: "\u2198",
  swarr: "\u2199",
  swarrow: "\u2199",
  LowerLeftArrow: "\u2199",
  lArr: "\u21D0",
  Leftarrow: "\u21D0",
  uArr: "\u21D1",
  Uparrow: "\u21D1",
  rArr: "\u21D2",
  Rightarrow: "\u21D2",
  dArr: "\u21D3",
  Downarrow: "\u21D3",
  hArr: "\u21D4",
  Leftrightarrow: "\u21D4",
  iff: "\u21D4",
  vArr: "\u21D5",
  Updownarrow: "\u21D5",
  lAarr: "\u21DA",
  Lleftarrow: "\u21DA",
  rAarr: "\u21DB",
  Rrightarrow: "\u21DB",
  lrarr: "\u21C6",
  leftrightarrows: "\u21C6",
  rlarr: "\u21C4",
  rightleftarrows: "\u21C4",
  lrhar: "\u21CB",
  leftrightharpoons: "\u21CB",
  ReverseEquilibrium: "\u21CB",
  rlhar: "\u21CC",
  rightleftharpoons: "\u21CC",
  Equilibrium: "\u21CC",
  udarr: "\u21C5",
  UpArrowDownArrow: "\u21C5",
  duarr: "\u21F5",
  DownArrowUpArrow: "\u21F5",
  llarr: "\u21C7",
  leftleftarrows: "\u21C7",
  rrarr: "\u21C9",
  rightrightarrows: "\u21C9",
  ddarr: "\u21CA",
  downdownarrows: "\u21CA",
  har: "\u21BD",
  lhard: "\u21BD",
  leftharpoondown: "\u21BD",
  lharu: "\u21BC",
  leftharpoonup: "\u21BC",
  rhard: "\u21C1",
  rightharpoondown: "\u21C1",
  rharu: "\u21C0",
  rightharpoonup: "\u21C0",
  lsh: "\u21B0",
  Lsh: "\u21B0",
  rsh: "\u21B1",
  Rsh: "\u21B1",
  ldsh: "\u21B2",
  rdsh: "\u21B3",
  hookleftarrow: "\u21A9",
  hookrightarrow: "\u21AA",
  mapstoleft: "\u21A4",
  mapstoup: "\u21A5",
  map: "\u21A6",
  mapsto: "\u21A6",
  mapstodown: "\u21A7",
  crarr: "\u21B5",
  nleftarrow: "\u219A",
  nleftrightarrow: "\u21AE",
  nrightarrow: "\u219B",
  nrarr: "\u219B",
  larrtl: "\u21A2",
  rarrtl: "\u21A3",
  leftarrowtail: "\u21A2",
  rightarrowtail: "\u21A3",
  twoheadleftarrow: "\u219E",
  twoheadrightarrow: "\u21A0",
  Larr: "\u219E",
  Rarr: "\u21A0",
  larrhk: "\u21A9",
  rarrhk: "\u21AA",
  larrlp: "\u21AB",
  looparrowleft: "\u21AB",
  rarrlp: "\u21AC",
  looparrowright: "\u21AC",
  harrw: "\u21AD",
  leftrightsquigarrow: "\u21AD",
  nrarrw: "\u219D\u0338",
  rarrw: "\u219D",
  rightsquigarrow: "\u219D",
  larrbfs: "\u291F",
  rarrbfs: "\u2920",
  nvHarr: "\u2904",
  nvlArr: "\u2902",
  nvrArr: "\u2903",
  larrfs: "\u291D",
  rarrfs: "\u291E",
  Map: "\u2905",
  larrsim: "\u2973",
  rarrsim: "\u2974",
  harrcir: "\u2948",
  Uarrocir: "\u2949",
  lurdshar: "\u294A",
  ldrdhar: "\u2967",
  ldrushar: "\u294B",
  rdldhar: "\u2969",
  lrhard: "\u296D",
  uharr: "\u21BE",
  uharl: "\u21BF",
  dharr: "\u21C2",
  dharl: "\u21C3",
  Uarr: "\u219F",
  Darr: "\u21A1",
  zigrarr: "\u21DD",
  nwArr: "\u21D6",
  neArr: "\u21D7",
  seArr: "\u21D8",
  swArr: "\u21D9",
  nharr: "\u21AE",
  nhArr: "\u21CE",
  nlarr: "\u219A",
  nlArr: "\u21CD",
  nrArr: "\u21CF",
  larrb: "\u21E4",
  LeftArrowBar: "\u21E4",
  rarrb: "\u21E5",
  RightArrowBar: "\u21E5"
};
var SHAPES = {
  square: "\u25A1",
  Square: "\u25A1",
  squ: "\u25A1",
  squf: "\u25AA",
  squarf: "\u25AA",
  blacksquar: "\u25AA",
  blacksquare: "\u25AA",
  FilledVerySmallSquare: "\u25AA",
  blk34: "\u2593",
  blk12: "\u2592",
  blk14: "\u2591",
  block: "\u2588",
  srect: "\u25AD",
  rect: "\u25AD",
  sdot: "\u22C5",
  sdotb: "\u22A1",
  dotsquare: "\u22A1",
  triangle: "\u25B5",
  tri: "\u25B5",
  trine: "\u25B5",
  utri: "\u25B5",
  triangledown: "\u25BF",
  dtri: "\u25BF",
  tridown: "\u25BF",
  triangleleft: "\u25C3",
  ltri: "\u25C3",
  triangleright: "\u25B9",
  rtri: "\u25B9",
  blacktriangle: "\u25B4",
  utrif: "\u25B4",
  blacktriangledown: "\u25BE",
  dtrif: "\u25BE",
  blacktriangleleft: "\u25C2",
  ltrif: "\u25C2",
  blacktriangleright: "\u25B8",
  rtrif: "\u25B8",
  loz: "\u25CA",
  lozenge: "\u25CA",
  blacklozenge: "\u29EB",
  lozf: "\u29EB",
  bigcirc: "\u25EF",
  xcirc: "\u25EF",
  circ: "\u02C6",
  Circle: "\u25CB",
  cir: "\u25CB",
  o: "\u25CB",
  bullet: "\u2022",
  bull: "\u2022",
  hellip: "\u2026",
  mldr: "\u2026",
  nldr: "\u2025",
  boxh: "\u2500",
  HorizontalLine: "\u2500",
  boxv: "\u2502",
  boxdr: "\u250C",
  boxdl: "\u2510",
  boxur: "\u2514",
  boxul: "\u2518",
  boxvr: "\u251C",
  boxvl: "\u2524",
  boxhd: "\u252C",
  boxhu: "\u2534",
  boxvh: "\u253C",
  boxH: "\u2550",
  boxV: "\u2551",
  boxdR: "\u2552",
  boxDr: "\u2553",
  boxDR: "\u2554",
  boxDl: "\u2555",
  boxdL: "\u2556",
  boxDL: "\u2557",
  boxuR: "\u2558",
  boxUr: "\u2559",
  boxUR: "\u255A",
  boxUl: "\u255C",
  boxuL: "\u255B",
  boxUL: "\u255D",
  boxvR: "\u255E",
  boxVr: "\u255F",
  boxVR: "\u2560",
  boxVl: "\u2562",
  boxvL: "\u2561",
  boxVL: "\u2563",
  boxHd: "\u2564",
  boxhD: "\u2565",
  boxHD: "\u2566",
  boxHu: "\u2567",
  boxhU: "\u2568",
  boxHU: "\u2569",
  boxvH: "\u256A",
  boxVh: "\u256B",
  boxVH: "\u256C"
};
var PUNCTUATION = {
  excl: "!",
  iexcl: "\xA1",
  brvbar: "\xA6",
  sect: "\xA7",
  uml: "\xA8",
  copy: "\xA9",
  ordf: "\xAA",
  laquo: "\xAB",
  not: "\xAC",
  shy: "\xAD",
  reg: "\xAE",
  macr: "\xAF",
  deg: "\xB0",
  plusmn: "\xB1",
  sup2: "\xB2",
  sup3: "\xB3",
  acute: "\xB4",
  micro: "\xB5",
  para: "\xB6",
  middot: "\xB7",
  cedil: "\xB8",
  sup1: "\xB9",
  ordm: "\xBA",
  raquo: "\xBB",
  frac14: "\xBC",
  frac12: "\xBD",
  frac34: "\xBE",
  iquest: "\xBF",
  nbsp: "\xA0",
  comma: ",",
  period: ".",
  colon: ":",
  semi: ";",
  vert: "|",
  Verbar: "\u2016",
  verbar: "|",
  dblac: "\u02DD",
  circ: "\u02C6",
  caron: "\u02C7",
  breve: "\u02D8",
  dot: "\u02D9",
  ring: "\u02DA",
  ogon: "\u02DB",
  tilde: "\u02DC",
  DiacriticalGrave: "`",
  DiacriticalAcute: "\xB4",
  DiacriticalTilde: "\u02DC",
  DiacriticalDot: "\u02D9",
  DiacriticalDoubleAcute: "\u02DD",
  grave: "`"
};
var CURRENCY = {
  cent: "\xA2",
  pound: "\xA3",
  curren: "\xA4",
  yen: "\xA5",
  euro: "\u20AC",
  dollar: "$",
  fnof: "\u0192",
  inr: "\u20B9",
  af: "\u060B",
  birr: "\u1265\u122D",
  peso: "\u20B1",
  rub: "\u20BD",
  won: "\u20A9",
  yuan: "\xA5",
  cedil: "\xB8"
};
var FRACTIONS = {
  frac12: "\xBD",
  half: "\xBD",
  frac13: "\u2153",
  frac14: "\xBC",
  frac15: "\u2155",
  frac16: "\u2159",
  frac18: "\u215B",
  frac23: "\u2154",
  frac25: "\u2156",
  frac34: "\xBE",
  frac35: "\u2157",
  frac38: "\u215C",
  frac45: "\u2158",
  frac56: "\u215A",
  frac58: "\u215D",
  frac78: "\u215E",
  frasl: "\u2044"
};
var MISC_SYMBOLS = {
  trade: "\u2122",
  TRADE: "\u2122",
  telrec: "\u2315",
  target: "\u2316",
  ulcorn: "\u231C",
  ulcorner: "\u231C",
  urcorn: "\u231D",
  urcorner: "\u231D",
  dlcorn: "\u231E",
  llcorner: "\u231E",
  drcorn: "\u231F",
  lrcorner: "\u231F",
  intercal: "\u22BA",
  intcal: "\u22BA",
  oplus: "\u2295",
  CirclePlus: "\u2295",
  ominus: "\u2296",
  CircleMinus: "\u2296",
  otimes: "\u2297",
  CircleTimes: "\u2297",
  osol: "\u2298",
  odot: "\u2299",
  CircleDot: "\u2299",
  oast: "\u229B",
  circledast: "\u229B",
  odash: "\u229D",
  circleddash: "\u229D",
  ocirc: "\u229A",
  circledcirc: "\u229A",
  boxplus: "\u229E",
  plusb: "\u229E",
  boxminus: "\u229F",
  minusb: "\u229F",
  boxtimes: "\u22A0",
  timesb: "\u22A0",
  boxdot: "\u22A1",
  sdotb: "\u22A1",
  veebar: "\u22BB",
  vee: "\u2228",
  barvee: "\u22BD",
  and: "\u2227",
  wedge: "\u2227",
  Cap: "\u22D2",
  Cup: "\u22D3",
  Fork: "\u22D4",
  pitchfork: "\u22D4",
  epar: "\u22D5",
  ltlarr: "\u2976",
  nvap: "\u224D\u20D2",
  nvsim: "\u223C\u20D2",
  nvge: "\u2265\u20D2",
  nvle: "\u2264\u20D2",
  nvlt: "<\u20D2",
  nvgt: ">\u20D2",
  nvltrie: "\u22B4\u20D2",
  nvrtrie: "\u22B5\u20D2",
  Vdash: "\u22A9",
  dashv: "\u22A3",
  vDash: "\u22A8",
  Vvdash: "\u22AA",
  nvdash: "\u22AC",
  nvDash: "\u22AD",
  nVdash: "\u22AE",
  nVDash: "\u22AF"
};
var ALL_ENTITIES = {
  ...BASIC_LATIN,
  ...LATIN_ACCENTS,
  ...LATIN_EXTENDED,
  ...GREEK,
  ...CYRILLIC,
  ...MATH,
  ...MATH_ADVANCED,
  ...ARROWS,
  ...SHAPES,
  ...PUNCTUATION,
  ...CURRENCY,
  ...FRACTIONS,
  ...MISC_SYMBOLS
};
var XML = {
  amp: "&",
  apos: "'",
  gt: ">",
  lt: "<",
  quot: '"'
};
var COMMON_HTML = {
  nbsp: "\xA0",
  copy: "\xA9",
  reg: "\xAE",
  trade: "\u2122",
  mdash: "\u2014",
  ndash: "\u2013",
  hellip: "\u2026",
  laquo: "\xAB",
  raquo: "\xBB",
  lsquo: "\u2018",
  rsquo: "\u2019",
  ldquo: "\u201C",
  rdquo: "\u201D",
  bull: "\u2022",
  para: "\xB6",
  sect: "\xA7",
  deg: "\xB0",
  frac12: "\xBD",
  frac14: "\xBC",
  frac34: "\xBE"
};

// ../../node_modules/@nodable/entities/src/EntityDecoder.js
var ENTITY_ACTION = Object.freeze({
  /** Resolve and expand the entity normally. */
  ALLOW: "allow",
  /** Silently skip this entity — it will not be registered. */
  BLOCK: "block",
  /** Throw an error, aborting entity registration entirely. */
  THROW: "throw"
});
var SPECIAL_CHARS = new Set("!?\\\\/[]$%{}^&*()<>|+");
function validateEntityName(name) {
  if (name[0] === "#") {
    throw new Error(`[EntityReplacer] Invalid character '#' in entity name: "${name}"`);
  }
  for (const ch of name) {
    if (SPECIAL_CHARS.has(ch)) {
      throw new Error(`[EntityReplacer] Invalid character '${ch}' in entity name: "${name}"`);
    }
  }
  return name;
}
function mergeEntityMaps(...maps) {
  const out = /* @__PURE__ */ Object.create(null);
  for (const map of maps) {
    if (!map) continue;
    for (const key of Object.keys(map)) {
      const raw = map[key];
      if (typeof raw === "string") {
        out[key] = raw;
      } else if (raw && typeof raw === "object" && raw.val !== void 0) {
        const val = raw.val;
        if (typeof val === "string") {
          out[key] = val;
        }
      }
    }
  }
  return out;
}
var LIMIT_TIER_EXTERNAL = "external";
var LIMIT_TIER_BASE = "base";
var LIMIT_TIER_ALL = "all";
function parseLimitTiers(raw) {
  if (!raw || raw === LIMIT_TIER_EXTERNAL) return /* @__PURE__ */ new Set([LIMIT_TIER_EXTERNAL]);
  if (raw === LIMIT_TIER_ALL) return /* @__PURE__ */ new Set([LIMIT_TIER_ALL]);
  if (raw === LIMIT_TIER_BASE) return /* @__PURE__ */ new Set([LIMIT_TIER_BASE]);
  if (Array.isArray(raw)) return new Set(raw);
  return /* @__PURE__ */ new Set([LIMIT_TIER_EXTERNAL]);
}
var NCR_LEVEL = Object.freeze({ allow: 0, leave: 1, remove: 2, throw: 3 });
var XML10_ALLOWED_C0 = /* @__PURE__ */ new Set([9, 10, 13]);
function parseNCRConfig(ncr) {
  if (!ncr) {
    return { xmlVersion: 1, onLevel: NCR_LEVEL.allow, nullLevel: NCR_LEVEL.remove };
  }
  const xmlVersion = ncr.xmlVersion === 1.1 ? 1.1 : 1;
  const onLevel = NCR_LEVEL[ncr.onNCR] ?? NCR_LEVEL.allow;
  const nullLevel = NCR_LEVEL[ncr.nullNCR] ?? NCR_LEVEL.remove;
  const clampedNull = Math.max(nullLevel, NCR_LEVEL.remove);
  return { xmlVersion, onLevel, nullLevel: clampedNull };
}
var EntityDecoder2 = class {
  /**
   * @param {object} [options]
   * @param {object|null}  [options.namedEntities]        — extra named entities merged into base map
   * @param {object}  [options.limit]                 — security limits
   * @param {number}       [options.limit.maxTotalExpansions=0]  — 0 = unlimited
   * @param {number}       [options.limit.maxExpandedLength=0]   — 0 = unlimited
   * @param {'external'|'base'|'all'|string[]} [options.limit.applyLimitsTo='external']
   *   Which entity tiers count against the security limits:
   *   - 'external' (default) — only input/runtime + persistent external entities
   *   - 'base'               — only DEFAULT_XML_ENTITIES + namedEntities
   *   - 'all'                — every entity regardless of tier
   *   - string[]             — explicit combination, e.g. ['external', 'base']
   * @param {((resolved: string, original: string) => string)|null} [options.postCheck=null]
   * @param {string[]} [options.remove=[]] — entity names (e.g. ['nbsp', '#13']) to delete (replace with empty string)
   * @param {string[]} [options.leave=[]]  — entity names to keep as literal (unchanged in output)
   * @param {object}   [options.ncr]       — Numeric Character Reference controls
   * @param {1.0|1.1}  [options.ncr.xmlVersion=1.0]
   *   XML version governing which codepoint ranges are restricted:
   *   - 1.0 — C0 controls U+0001–U+001F (except U+0009/000A/000D) are prohibited
   *   - 1.1 — C0 controls are allowed when written as NCRs; C1 (U+007F–U+009F) decoded as-is
   * @param {'allow'|'leave'|'remove'|'throw'} [options.ncr.onNCR='allow']
   *   Base action for numeric references. Severity order: allow < leave < remove < throw.
   *   For codepoint ranges that carry a minimum level (surrogates → remove, XML 1.0 C0 → remove),
   *   the effective action is max(onNCR, rangeMinimum).
   * @param {'remove'|'throw'} [options.ncr.nullNCR='remove']
   *   Action for U+0000 (null). 'allow' and 'leave' are clamped to 'remove' since null is never safe.
   * @param {((name: string, value: string) => 'allow'|'block'|'throw')|null} [options.onExternalEntity=null]
   *   Hook called when an external entity is registered via `setExternalEntities()` or
   *   `addExternalEntity()`. Return `ENTITY_ACTION.ALLOW` to accept the entity,
   *   `ENTITY_ACTION.BLOCK` to silently skip it, or `ENTITY_ACTION.THROW` to abort with an error.
   * @param {((name: string, value: string) => 'allow'|'block'|'throw')|null} [options.onInputEntity=null]
   *   Hook called when an input entity is registered via `addInputEntities()`. Return
   *   `ENTITY_ACTION.ALLOW` to accept, `ENTITY_ACTION.BLOCK` to silently skip, or
   *   `ENTITY_ACTION.THROW` to abort with an error.
   */
  constructor(options = {}) {
    this._limit = options.limit || {};
    this._maxTotalExpansions = this._limit.maxTotalExpansions || 0;
    this._maxExpandedLength = this._limit.maxExpandedLength || 0;
    this._postCheck = typeof options.postCheck === "function" ? options.postCheck : (r) => r;
    this._limitTiers = parseLimitTiers(this._limit.applyLimitsTo ?? LIMIT_TIER_EXTERNAL);
    this._numericAllowed = options.numericAllowed ?? true;
    this._baseMap = mergeEntityMaps(XML, options.namedEntities || null);
    this._externalMap = /* @__PURE__ */ Object.create(null);
    this._inputMap = /* @__PURE__ */ Object.create(null);
    this._totalExpansions = 0;
    this._expandedLength = 0;
    this._removeSet = new Set(options.remove && Array.isArray(options.remove) ? options.remove : []);
    this._leaveSet = new Set(options.leave && Array.isArray(options.leave) ? options.leave : []);
    const ncrCfg = parseNCRConfig(options.ncr);
    this._ncrXmlVersion = ncrCfg.xmlVersion;
    this._ncrOnLevel = ncrCfg.onLevel;
    this._ncrNullLevel = ncrCfg.nullLevel;
    this._onExternalEntity = typeof options.onExternalEntity === "function" ? options.onExternalEntity : null;
    this._onInputEntity = typeof options.onInputEntity === "function" ? options.onInputEntity : null;
  }
  // -------------------------------------------------------------------------
  // Private: registration hook dispatch
  // -------------------------------------------------------------------------
  /**
   * Invoke a registration hook for a single entity name/value pair.
   * Returns true when the entity should be accepted, false when it should be
   * silently skipped (BLOCK), and throws when the hook returns THROW.
   *
   * @param {((name: string, value: string) => 'allow'|'block'|'throw')|null} hook
   * @param {string} name
   * @param {string} value
   * @param {string} context  — used in error messages ('external' | 'input')
   * @returns {boolean}  true = accept, false = skip
   */
  _applyRegistrationHook(hook, name, value, context) {
    if (!hook) return true;
    const action = hook(name, value);
    if (action === ENTITY_ACTION.BLOCK) return false;
    if (action === ENTITY_ACTION.THROW) {
      throw new Error(
        `[EntityDecoder] Registration of ${context} entity "&${name};" was rejected by hook`
      );
    }
    return true;
  }
  // -------------------------------------------------------------------------
  // Persistent external entity registration
  // -------------------------------------------------------------------------
  /**
   * Replace the full set of persistent external entities.
   * All keys are validated — throws on invalid characters.
   * If `onExternalEntity` is set, it is called once per entry; entries that
   * return `ENTITY_ACTION.BLOCK` are silently omitted, `ENTITY_ACTION.THROW`
   * aborts the whole call.
   * @param {Record<string, string | { regex?: RegExp, val: string }>} map
   */
  setExternalEntities(map) {
    if (map) {
      for (const key of Object.keys(map)) {
        validateEntityName(key);
      }
    }
    if (!this._onExternalEntity) {
      this._externalMap = mergeEntityMaps(map);
      return;
    }
    const flat = mergeEntityMaps(map);
    const filtered = /* @__PURE__ */ Object.create(null);
    for (const [name, value] of Object.entries(flat)) {
      if (this._applyRegistrationHook(this._onExternalEntity, name, value, "external")) {
        filtered[name] = value;
      }
    }
    this._externalMap = filtered;
  }
  /**
   * Add a single persistent external entity.
   * If `onExternalEntity` is set it is called before the entity is stored;
   * `ENTITY_ACTION.BLOCK` silently skips storage, `ENTITY_ACTION.THROW` raises.
   * @param {string} key
   * @param {string} value
   */
  addExternalEntity(key, value) {
    validateEntityName(key);
    if (typeof value === "string" && value.indexOf("&") === -1) {
      if (this._applyRegistrationHook(this._onExternalEntity, key, value, "external")) {
        this._externalMap[key] = value;
      }
    }
  }
  // -------------------------------------------------------------------------
  // Input / runtime entity registration (per document)
  // -------------------------------------------------------------------------
  /**
   * Inject DOCTYPE entities for the current document.
   * Also resets per-document expansion counters.
   * If `onInputEntity` is set it is called once per entry; entries returning
   * `ENTITY_ACTION.BLOCK` are silently omitted, `ENTITY_ACTION.THROW` aborts.
   * @param {Record<string, string | { regx?: RegExp, regex?: RegExp, val: string }>} map
   */
  addInputEntities(map) {
    this._totalExpansions = 0;
    this._expandedLength = 0;
    if (!this._onInputEntity) {
      this._inputMap = mergeEntityMaps(map);
      return;
    }
    const flat = mergeEntityMaps(map);
    const filtered = /* @__PURE__ */ Object.create(null);
    for (const [name, value] of Object.entries(flat)) {
      if (this._applyRegistrationHook(this._onInputEntity, name, value, "input")) {
        filtered[name] = value;
      }
    }
    this._inputMap = filtered;
  }
  // -------------------------------------------------------------------------
  // Per-document reset
  // -------------------------------------------------------------------------
  /**
   * Wipe input/runtime entities and reset counters.
   * Call this before processing each new document.
   * @returns {this}
   */
  reset() {
    this._inputMap = /* @__PURE__ */ Object.create(null);
    this._totalExpansions = 0;
    this._expandedLength = 0;
    return this;
  }
  // -------------------------------------------------------------------------
  // XML version (can be set after construction, e.g. once parser reads <?xml?>)
  // -------------------------------------------------------------------------
  /**
   * Update the XML version used for NCR classification.
   * Call this as soon as the document's `<?xml version="...">` declaration is parsed.
   * @param {1.0|1.1|number} version
   */
  setXmlVersion(version) {
    this._ncrXmlVersion = version === 1.1 ? 1.1 : 1;
  }
  // -------------------------------------------------------------------------
  // Primary API
  // -------------------------------------------------------------------------
  /**
   * Replace all entity references in `str` in a single pass.
   *
   * @param {string} str
   * @returns {string}
   */
  decode(str) {
    if (typeof str !== "string" || str.length === 0) return str;
    if (str.indexOf("&") === -1) return str;
    const original = str;
    const chunks = [];
    const len = str.length;
    let last = 0;
    let i = 0;
    const limitExpansions = this._maxTotalExpansions > 0;
    const limitLength = this._maxExpandedLength > 0;
    const checkLimits = limitExpansions || limitLength;
    while (i < len) {
      if (str.charCodeAt(i) !== 38) {
        i++;
        continue;
      }
      let j = i + 1;
      while (j < len && str.charCodeAt(j) !== 59 && j - i <= 32) j++;
      if (j >= len || str.charCodeAt(j) !== 59) {
        i++;
        continue;
      }
      const token = str.slice(i + 1, j);
      if (token.length === 0) {
        i++;
        continue;
      }
      let replacement;
      let tier;
      if (this._removeSet.has(token)) {
        replacement = "";
        if (tier === void 0) {
          tier = LIMIT_TIER_EXTERNAL;
        }
      } else if (this._leaveSet.has(token)) {
        i++;
        continue;
      } else if (token.charCodeAt(0) === 35) {
        const ncrResult = this._resolveNCR(token);
        if (ncrResult === void 0) {
          i++;
          continue;
        }
        replacement = ncrResult;
        tier = LIMIT_TIER_BASE;
      } else {
        const resolved = this._resolveName(token);
        replacement = resolved?.value;
        tier = resolved?.tier;
      }
      if (replacement === void 0) {
        i++;
        continue;
      }
      if (i > last) chunks.push(str.slice(last, i));
      chunks.push(replacement);
      last = j + 1;
      i = last;
      if (checkLimits && this._tierCounts(tier)) {
        if (limitExpansions) {
          this._totalExpansions++;
          if (this._totalExpansions > this._maxTotalExpansions) {
            throw new Error(
              `[EntityReplacer] Entity expansion count limit exceeded: ${this._totalExpansions} > ${this._maxTotalExpansions}`
            );
          }
        }
        if (limitLength) {
          const delta = replacement.length - (token.length + 2);
          if (delta > 0) {
            this._expandedLength += delta;
            if (this._expandedLength > this._maxExpandedLength) {
              throw new Error(
                `[EntityReplacer] Expanded content length limit exceeded: ${this._expandedLength} > ${this._maxExpandedLength}`
              );
            }
          }
        }
      }
    }
    if (last < len) chunks.push(str.slice(last));
    const result2 = chunks.length === 0 ? str : chunks.join("");
    return this._postCheck(result2, original);
  }
  // -------------------------------------------------------------------------
  // Private: limit tier check
  // -------------------------------------------------------------------------
  /**
   * Returns true if a resolved entity of the given tier should count
   * against the expansion/length limits.
   * @param {string} tier  — LIMIT_TIER_EXTERNAL | LIMIT_TIER_BASE
   * @returns {boolean}
   */
  _tierCounts(tier) {
    if (this._limitTiers.has(LIMIT_TIER_ALL)) return true;
    return this._limitTiers.has(tier);
  }
  // -------------------------------------------------------------------------
  // Private: entity resolution
  // -------------------------------------------------------------------------
  /**
   * Resolve a named entity token (without & and ;).
   * Priority: inputMap > externalMap > baseMap
   * Returns the resolved value tagged with its limit tier.
   *
   * @param {string} name
   * @returns {{ value: string, tier: string }|undefined}
   */
  _resolveName(name) {
    if (name in this._inputMap) return { value: this._inputMap[name], tier: LIMIT_TIER_EXTERNAL };
    if (name in this._externalMap) return { value: this._externalMap[name], tier: LIMIT_TIER_EXTERNAL };
    if (name in this._baseMap) return { value: this._baseMap[name], tier: LIMIT_TIER_BASE };
    return void 0;
  }
  /**
   * Classify a codepoint and return the minimum action level that must be applied.
   * Returns -1 when no minimum is imposed (normal allow path).
   *
   * Ranges checked (in priority order):
   *   1. U+0000            — null, governed by nullNCR (always ≥ remove)
   *   2. U+D800–U+DFFF     — surrogates, always prohibited (min: remove)
   *   3. U+0001–U+001F \ {0x09,0x0A,0x0D}  — XML 1.0 restricted C0 (min: remove)
   *      (skipped in XML 1.1 — C0 controls are allowed when written as NCRs)
   *
   * @param {number} cp  — codepoint
   * @returns {number}   — minimum NCR_LEVEL value, or -1 for no restriction
   */
  _classifyNCR(cp) {
    if (cp === 0) return this._ncrNullLevel;
    if (cp >= 55296 && cp <= 57343) return NCR_LEVEL.remove;
    if (this._ncrXmlVersion === 1) {
      if (cp >= 1 && cp <= 31 && !XML10_ALLOWED_C0.has(cp)) return NCR_LEVEL.remove;
    }
    return -1;
  }
  /**
   * Execute a resolved NCR action.
   *
   * @param {number} action   — NCR_LEVEL value
   * @param {string} token    — raw token (e.g. '#38') for error messages
   * @param {number} cp       — codepoint, used only for error messages
   * @returns {string|undefined}
   *   - decoded character string  → 'allow'
   *   - ''                        → 'remove'
   *   - undefined                 → 'leave' (caller must skip past '&' only)
   *   - throws Error              → 'throw'
   */
  _applyNCRAction(action, token, cp) {
    switch (action) {
      case NCR_LEVEL.allow:
        return String.fromCodePoint(cp);
      case NCR_LEVEL.remove:
        return "";
      case NCR_LEVEL.leave:
        return void 0;
      // signal: keep literal
      case NCR_LEVEL.throw:
        throw new Error(
          `[EntityDecoder] Prohibited numeric character reference &${token}; (U+${cp.toString(16).toUpperCase().padStart(4, "0")})`
        );
      default:
        return String.fromCodePoint(cp);
    }
  }
  /**
   * Full NCR resolution pipeline for a numeric token.
   *
   * Steps:
   *   1. Parse the codepoint (decimal or hex).
   *   2. Validate the raw codepoint range (NaN, <0, >0x10FFFF).
   *   3. If numericAllowed is false and no minimum restriction applies → leave as-is.
   *   4. Classify the codepoint to find the minimum required action level.
   *   5. Resolve effective action = max(onNCR, minimum).
   *   6. Apply and return.
   *
   * @param {string} token  — e.g. '#38', '#x26', '#X26'
   * @returns {string|undefined}
   *   - string (incl. '')  — replacement ('' = remove)
   *   - undefined          — leave original &token; as-is
   */
  _resolveNCR(token) {
    const second = token.charCodeAt(1);
    let cp;
    if (second === 120 || second === 88) {
      cp = parseInt(token.slice(2), 16);
    } else {
      cp = parseInt(token.slice(1), 10);
    }
    if (Number.isNaN(cp) || cp < 0 || cp > 1114111) return void 0;
    const minimum = this._classifyNCR(cp);
    if (!this._numericAllowed && minimum < NCR_LEVEL.remove) return void 0;
    const effective = minimum === -1 ? this._ncrOnLevel : Math.max(this._ncrOnLevel, minimum);
    return this._applyNCRAction(effective, token, cp);
  }
};

// ../../node_modules/fast-xml-parser/src/xmlparser/OptionsBuilder.js
var defaultOnDangerousProperty = (name) => {
  if (DANGEROUS_PROPERTY_NAMES.includes(name)) {
    return "__" + name;
  }
  return name;
};
var defaultOptions2 = {
  preserveOrder: false,
  attributeNamePrefix: "@_",
  attributesGroupName: false,
  textNodeName: "#text",
  ignoreAttributes: true,
  removeNSPrefix: false,
  // remove NS from tag name or attribute name if true
  allowBooleanAttributes: false,
  //a tag can have attributes without any value
  //ignoreRootElement : false,
  parseTagValue: true,
  parseAttributeValue: false,
  trimValues: true,
  //Trim string values of tag and attributes
  cdataPropName: false,
  numberParseOptions: {
    hex: true,
    leadingZeros: true,
    eNotation: true,
    unicode: false
  },
  tagValueProcessor: function(tagName, val) {
    return val;
  },
  attributeValueProcessor: function(attrName, val) {
    return val;
  },
  stopNodes: [],
  //nested tags will not be parsed even for errors
  alwaysCreateTextNode: false,
  isArray: () => false,
  commentPropName: false,
  unpairedTags: [],
  processEntities: true,
  htmlEntities: false,
  entityDecoder: null,
  ignoreDeclaration: false,
  ignorePiTags: false,
  transformTagName: false,
  transformAttributeName: false,
  updateTag: function(tagName, jPath, attrs) {
    return tagName;
  },
  // skipEmptyListItem: false
  captureMetaData: false,
  maxNestedTags: 100,
  strictReservedNames: true,
  jPath: true,
  // if true, pass jPath string to callbacks; if false, pass matcher instance
  onDangerousProperty: defaultOnDangerousProperty
};
function validatePropertyName(propertyName, optionName) {
  if (typeof propertyName !== "string") {
    return;
  }
  const normalized = propertyName.toLowerCase();
  if (DANGEROUS_PROPERTY_NAMES.some((dangerous) => normalized === dangerous.toLowerCase())) {
    throw new Error(
      `[SECURITY] Invalid ${optionName}: "${propertyName}" is a reserved JavaScript keyword that could cause prototype pollution`
    );
  }
  if (criticalProperties.some((dangerous) => normalized === dangerous.toLowerCase())) {
    throw new Error(
      `[SECURITY] Invalid ${optionName}: "${propertyName}" is a reserved JavaScript keyword that could cause prototype pollution`
    );
  }
}
function normalizeProcessEntities(value, htmlEntities) {
  if (typeof value === "boolean") {
    return {
      enabled: value,
      // true or false
      maxEntitySize: 1e4,
      maxExpansionDepth: 1e4,
      maxTotalExpansions: Infinity,
      maxExpandedLength: 1e5,
      maxEntityCount: 1e3,
      allowedTags: null,
      tagFilter: null,
      appliesTo: "all"
    };
  }
  if (typeof value === "object" && value !== null) {
    return {
      enabled: value.enabled !== false,
      maxEntitySize: Math.max(1, value.maxEntitySize ?? 1e4),
      maxExpansionDepth: Math.max(1, value.maxExpansionDepth ?? 1e4),
      maxTotalExpansions: Math.max(1, value.maxTotalExpansions ?? Infinity),
      maxExpandedLength: Math.max(1, value.maxExpandedLength ?? 1e5),
      maxEntityCount: Math.max(1, value.maxEntityCount ?? 1e3),
      allowedTags: value.allowedTags ?? null,
      tagFilter: value.tagFilter ?? null,
      appliesTo: value.appliesTo ?? "all"
    };
  }
  return normalizeProcessEntities(true);
}
var buildOptions = function(options) {
  const built = Object.assign({}, defaultOptions2, options);
  const propertyNameOptions = [
    { value: built.attributeNamePrefix, name: "attributeNamePrefix" },
    { value: built.attributesGroupName, name: "attributesGroupName" },
    { value: built.textNodeName, name: "textNodeName" },
    { value: built.cdataPropName, name: "cdataPropName" },
    { value: built.commentPropName, name: "commentPropName" }
  ];
  for (const { value, name } of propertyNameOptions) {
    if (value) {
      validatePropertyName(value, name);
    }
  }
  if (built.onDangerousProperty === null) {
    built.onDangerousProperty = defaultOnDangerousProperty;
  }
  built.processEntities = normalizeProcessEntities(built.processEntities, built.htmlEntities);
  built.unpairedTagsSet = new Set(built.unpairedTags);
  if (built.stopNodes && Array.isArray(built.stopNodes)) {
    built.stopNodes = built.stopNodes.map((node) => {
      if (typeof node === "string" && node.startsWith("*.")) {
        return ".." + node.substring(2);
      }
      return node;
    });
  }
  return built;
};

// ../../node_modules/fast-xml-parser/src/xmlparser/xmlNode.js
var METADATA_SYMBOL;
if (typeof Symbol !== "function") {
  METADATA_SYMBOL = "@@xmlMetadata";
} else {
  METADATA_SYMBOL = /* @__PURE__ */ Symbol("XML Node Metadata");
}
var XmlNode = class {
  constructor(tagname) {
    this.tagname = tagname;
    this.child = [];
    this[":@"] = /* @__PURE__ */ Object.create(null);
  }
  add(key, val) {
    if (key === "__proto__") key = "#__proto__";
    this.child.push({ [key]: val });
  }
  addChild(node, startIndex) {
    if (node.tagname === "__proto__") node.tagname = "#__proto__";
    if (node[":@"] && Object.keys(node[":@"]).length > 0) {
      this.child.push({ [node.tagname]: node.child, [":@"]: node[":@"] });
    } else {
      this.child.push({ [node.tagname]: node.child });
    }
    if (startIndex !== void 0) {
      this.child[this.child.length - 1][METADATA_SYMBOL] = { startIndex };
    }
  }
  /** symbol used for metadata */
  static getMetaDataSymbol() {
    return METADATA_SYMBOL;
  }
};

// ../../node_modules/xml-naming/src/index.js
var nameStartChar10 = ":A-Za-z_\xC0-\xD6\xD8-\xF6\xF8-\u02FF\u0370-\u037D\u037F-\u0486\u0488-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD";
var nameChar10 = nameStartChar10 + "\\-\\.\\d\xB7\u0300-\u036F\u203F-\u2040";
var nameStartChar11 = ":A-Za-z_\xC0-\u02FF\u0370-\u037D\u037F-\u0486\u0488-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD\u{10000}-\u{EFFFF}";
var nameChar11 = nameStartChar11 + "\\-\\.\\d\xB7\u0300-\u036F\u0487\u203F-\u2040";
var buildRegexes = (startChar, char, flags = "") => {
  const ncStart = startChar.replace(":", "");
  const ncChar = char.replace(":", "");
  const ncNamePat = `[${ncStart}][${ncChar}]*`;
  return {
    name: new RegExp(`^[${startChar}][${char}]*$`, flags),
    ncName: new RegExp(`^${ncNamePat}$`, flags),
    qName: new RegExp(`^${ncNamePat}(?::${ncNamePat})?$`, flags),
    nmToken: new RegExp(`^[${char}]+$`, flags),
    nmTokens: new RegExp(`^[${char}]+(?:\\s+[${char}]+)*$`, flags)
  };
};
var regexes10 = buildRegexes(nameStartChar10, nameChar10);
var regexes11 = buildRegexes(nameStartChar11, nameChar11, "u");
var getRegexes = (xmlVersion = "1.0") => xmlVersion === "1.1" ? regexes11 : regexes10;
var qName = (str, { xmlVersion = "1.0" } = {}) => getRegexes(xmlVersion).qName.test(str);

// ../../node_modules/fast-xml-parser/src/xmlparser/DocTypeReader.js
var DocTypeReader = class {
  constructor(options, xmlVersion) {
    this.suppressValidationErr = !options;
    this.options = options;
    this.xmlVersion = xmlVersion || 1;
  }
  setXmlVersion(xmlVersion = 1) {
    this.xmlVersion = xmlVersion;
  }
  readDocType(xmlData, i) {
    const entities = /* @__PURE__ */ Object.create(null);
    let entityCount = 0;
    if (xmlData[i + 3] === "O" && xmlData[i + 4] === "C" && xmlData[i + 5] === "T" && xmlData[i + 6] === "Y" && xmlData[i + 7] === "P" && xmlData[i + 8] === "E") {
      i = i + 9;
      let angleBracketsCount = 1;
      let hasBody = false, comment = false;
      let exp = "";
      for (; i < xmlData.length; i++) {
        if (xmlData[i] === "<" && !comment) {
          if (hasBody && hasSeq(xmlData, "!ENTITY", i)) {
            i += 7;
            let entityName, val;
            [entityName, val, i] = this.readEntityExp(xmlData, i + 1, this.suppressValidationErr);
            if (val.indexOf("&") === -1) {
              if (this.options.enabled !== false && this.options.maxEntityCount != null && entityCount >= this.options.maxEntityCount) {
                throw new Error(
                  `Entity count (${entityCount + 1}) exceeds maximum allowed (${this.options.maxEntityCount})`
                );
              }
              entities[entityName] = val;
              entityCount++;
            }
          } else if (hasBody && hasSeq(xmlData, "!ELEMENT", i)) {
            i += 8;
            const { index } = this.readElementExp(xmlData, i + 1);
            i = index;
          } else if (hasBody && hasSeq(xmlData, "!ATTLIST", i)) {
            i += 8;
          } else if (hasBody && hasSeq(xmlData, "!NOTATION", i)) {
            i += 9;
            const { index } = this.readNotationExp(xmlData, i + 1, this.suppressValidationErr);
            i = index;
          } else if (hasSeq(xmlData, "!--", i)) comment = true;
          else throw new Error(`Invalid DOCTYPE`);
          angleBracketsCount++;
          exp = "";
        } else if (xmlData[i] === ">") {
          if (comment) {
            if (xmlData[i - 1] === "-" && xmlData[i - 2] === "-") {
              comment = false;
              angleBracketsCount--;
            }
          } else {
            angleBracketsCount--;
          }
          if (angleBracketsCount === 0) {
            break;
          }
        } else if (xmlData[i] === "[") {
          hasBody = true;
        } else {
          exp += xmlData[i];
        }
      }
      if (angleBracketsCount !== 0) {
        throw new Error(`Unclosed DOCTYPE`);
      }
    } else {
      throw new Error(`Invalid Tag instead of DOCTYPE`);
    }
    return { entities, i };
  }
  readEntityExp(xmlData, i) {
    i = skipWhitespace(xmlData, i);
    const startIndex = i;
    while (i < xmlData.length && !/\s/.test(xmlData[i]) && xmlData[i] !== '"' && xmlData[i] !== "'") {
      i++;
    }
    let entityName = xmlData.substring(startIndex, i);
    validateEntityName2(entityName, { xmlVersion: this.xmlVersion });
    i = skipWhitespace(xmlData, i);
    if (!this.suppressValidationErr) {
      if (xmlData.substring(i, i + 6).toUpperCase() === "SYSTEM") {
        throw new Error("External entities are not supported");
      } else if (xmlData[i] === "%") {
        throw new Error("Parameter entities are not supported");
      }
    }
    let entityValue = "";
    [i, entityValue] = this.readIdentifierVal(xmlData, i, "entity");
    if (this.options.enabled !== false && this.options.maxEntitySize != null && entityValue.length > this.options.maxEntitySize) {
      throw new Error(
        `Entity "${entityName}" size (${entityValue.length}) exceeds maximum allowed size (${this.options.maxEntitySize})`
      );
    }
    i--;
    return [entityName, entityValue, i];
  }
  readNotationExp(xmlData, i) {
    i = skipWhitespace(xmlData, i);
    const startIndex = i;
    while (i < xmlData.length && !/\s/.test(xmlData[i])) {
      i++;
    }
    let notationName = xmlData.substring(startIndex, i);
    !this.suppressValidationErr && validateEntityName2(notationName, { xmlVersion: this.xmlVersion });
    i = skipWhitespace(xmlData, i);
    const identifierType = xmlData.substring(i, i + 6).toUpperCase();
    if (!this.suppressValidationErr && identifierType !== "SYSTEM" && identifierType !== "PUBLIC") {
      throw new Error(`Expected SYSTEM or PUBLIC, found "${identifierType}"`);
    }
    i += identifierType.length;
    i = skipWhitespace(xmlData, i);
    let publicIdentifier = null;
    let systemIdentifier = null;
    if (identifierType === "PUBLIC") {
      [i, publicIdentifier] = this.readIdentifierVal(xmlData, i, "publicIdentifier");
      i = skipWhitespace(xmlData, i);
      if (xmlData[i] === '"' || xmlData[i] === "'") {
        [i, systemIdentifier] = this.readIdentifierVal(xmlData, i, "systemIdentifier");
      }
    } else if (identifierType === "SYSTEM") {
      [i, systemIdentifier] = this.readIdentifierVal(xmlData, i, "systemIdentifier");
      if (!this.suppressValidationErr && !systemIdentifier) {
        throw new Error("Missing mandatory system identifier for SYSTEM notation");
      }
    }
    return { notationName, publicIdentifier, systemIdentifier, index: --i };
  }
  readIdentifierVal(xmlData, i, type) {
    let identifierVal = "";
    const startChar = xmlData[i];
    if (startChar !== '"' && startChar !== "'") {
      throw new Error(`Expected quoted string, found "${startChar}"`);
    }
    i++;
    const startIndex = i;
    while (i < xmlData.length && xmlData[i] !== startChar) {
      i++;
    }
    identifierVal = xmlData.substring(startIndex, i);
    if (xmlData[i] !== startChar) {
      throw new Error(`Unterminated ${type} value`);
    }
    i++;
    return [i, identifierVal];
  }
  readElementExp(xmlData, i) {
    i = skipWhitespace(xmlData, i);
    const startIndex = i;
    while (i < xmlData.length && !/\s/.test(xmlData[i])) {
      i++;
    }
    let elementName = xmlData.substring(startIndex, i);
    if (!this.suppressValidationErr && !qName(elementName, { xmlVersion: this.xmlVersion })) {
      throw new Error(`Invalid element name: "${elementName}"`);
    }
    i = skipWhitespace(xmlData, i);
    let contentModel = "";
    if (xmlData[i] === "E" && hasSeq(xmlData, "MPTY", i)) i += 4;
    else if (xmlData[i] === "A" && hasSeq(xmlData, "NY", i)) i += 2;
    else if (xmlData[i] === "(") {
      i++;
      const startIndex2 = i;
      while (i < xmlData.length && xmlData[i] !== ")") {
        i++;
      }
      contentModel = xmlData.substring(startIndex2, i);
      if (xmlData[i] !== ")") {
        throw new Error("Unterminated content model");
      }
    } else if (!this.suppressValidationErr) {
      throw new Error(`Invalid Element Expression, found "${xmlData[i]}"`);
    }
    return {
      elementName,
      contentModel: contentModel.trim(),
      index: i
    };
  }
  readAttlistExp(xmlData, i) {
    i = skipWhitespace(xmlData, i);
    let startIndex = i;
    while (i < xmlData.length && !/\s/.test(xmlData[i])) {
      i++;
    }
    let elementName = xmlData.substring(startIndex, i);
    validateEntityName2(elementName, { xmlVersion: this.xmlVersion });
    i = skipWhitespace(xmlData, i);
    startIndex = i;
    while (i < xmlData.length && !/\s/.test(xmlData[i])) {
      i++;
    }
    let attributeName = xmlData.substring(startIndex, i);
    if (!validateEntityName2(attributeName, { xmlVersion: this.xmlVersion })) {
      throw new Error(`Invalid attribute name: "${attributeName}"`);
    }
    i = skipWhitespace(xmlData, i);
    let attributeType = "";
    if (xmlData.substring(i, i + 8).toUpperCase() === "NOTATION") {
      attributeType = "NOTATION";
      i += 8;
      i = skipWhitespace(xmlData, i);
      if (xmlData[i] !== "(") {
        throw new Error(`Expected '(', found "${xmlData[i]}"`);
      }
      i++;
      let allowedNotations = [];
      while (i < xmlData.length && xmlData[i] !== ")") {
        const startIndex2 = i;
        while (i < xmlData.length && xmlData[i] !== "|" && xmlData[i] !== ")") {
          i++;
        }
        let notation = xmlData.substring(startIndex2, i);
        notation = notation.trim();
        if (!validateEntityName2(notation, { xmlVersion: this.xmlVersion })) {
          throw new Error(`Invalid notation name: "${notation}"`);
        }
        allowedNotations.push(notation);
        if (xmlData[i] === "|") {
          i++;
          i = skipWhitespace(xmlData, i);
        }
      }
      if (xmlData[i] !== ")") {
        throw new Error("Unterminated list of notations");
      }
      i++;
      attributeType += " (" + allowedNotations.join("|") + ")";
    } else {
      const startIndex2 = i;
      while (i < xmlData.length && !/\s/.test(xmlData[i])) {
        i++;
      }
      attributeType += xmlData.substring(startIndex2, i);
      const validTypes = ["CDATA", "ID", "IDREF", "IDREFS", "ENTITY", "ENTITIES", "NMTOKEN", "NMTOKENS"];
      if (!this.suppressValidationErr && !validTypes.includes(attributeType.toUpperCase())) {
        throw new Error(`Invalid attribute type: "${attributeType}"`);
      }
    }
    i = skipWhitespace(xmlData, i);
    let defaultValue = "";
    if (xmlData.substring(i, i + 8).toUpperCase() === "#REQUIRED") {
      defaultValue = "#REQUIRED";
      i += 8;
    } else if (xmlData.substring(i, i + 7).toUpperCase() === "#IMPLIED") {
      defaultValue = "#IMPLIED";
      i += 7;
    } else {
      [i, defaultValue] = this.readIdentifierVal(xmlData, i, "ATTLIST");
    }
    return {
      elementName,
      attributeName,
      attributeType,
      defaultValue,
      index: i
    };
  }
};
var skipWhitespace = (data, index) => {
  while (index < data.length && /\s/.test(data[index])) {
    index++;
  }
  return index;
};
function hasSeq(data, seq, i) {
  for (let j = 0; j < seq.length; j++) {
    if (seq[j] !== data[i + j + 1]) return false;
  }
  return true;
}
function validateEntityName2(name, xmlVersion) {
  if (qName(name, { xmlVersion }))
    return name;
  else
    throw new Error(`Invalid entity name ${name}`);
}

// ../../node_modules/anynum/digitTable.js
var SCRIPT_ZEROS = [
  // Basic Latin (ASCII) — included for completeness / pass-through
  48,
  // 0-9
  // Arabic scripts
  1632,
  // Arabic-Indic ٠١٢٣٤٥٦٧٨٩
  1776,
  // Extended Arabic-Indic (Urdu/Persian/Sindhi) ۰۱۲۳
  // Indic scripts
  2406,
  // Devanagari ०१२३४५६७८९
  2534,
  // Bengali ০১২৩৪৫৬৭৮৯
  2662,
  // Gurmukhi ੦੧੨੩੪੫੬੭੮੯
  2790,
  // Gujarati ૦૧૨૩૪૫૬૭૮૯
  2918,
  // Odia ୦୧୨୩୪୫୬୭୮୯
  3046,
  // Tamil ௦௧௨௩௪௫௬௭௮௯
  3174,
  // Telugu ౦౧౨౩౪౫౬౭౮౯
  3302,
  // Kannada ೦೧೨೩೪೫೬೭೮೯
  3430,
  // Malayalam ൦൧൨൩൪൫൬൭൮൯
  3558,
  // Sinhala Archaic ෦෧෨෩෪෫෬෭෮෯
  // Southeast Asian scripts
  3664,
  // Thai ๐๑๒๓๔๕๖๗๘๙
  3792,
  // Lao ໐໑໒໓໔໕໖໗໘໙
  3872,
  // Tibetan ༠༡༢༣༤༥༦༧༨༩
  4160,
  // Myanmar ၀၁၂၃၄၅၆၇၈၉
  4240,
  // Myanmar Shan ႐႑႒႓႔႕႖႗႘႙
  6112,
  // Khmer ០១២៣៤៥៦៧៨៩
  6160,
  // Mongolian ᠐᠑᠒᠓᠔᠕᠖᠗᠘᠙
  6470,
  // Limbu ᥆᥇᥈᥉᥊᥋᥌᥍᥎᥏
  6608,
  // New Tai Lue ᧐᧑᧒᧓᧔᧕᧖᧗᧘᧙
  6784,
  // Tai Tham Hora ᪀᪁᪂᪃᪄᪅᪆᪇᪈᪉
  6800,
  // Tai Tham Tham ᪐᪑᪒᪓᪔᪕᪖᪗᪘᪙
  6992,
  // Balinese ᭐᭑᭒᭓᭔᭕᭖᭗᭘᭙
  7088,
  // Sundanese ᮰᮱᮲᮳᮴᮵᮶᮷᮸᮹
  7232,
  // Lepcha ᱀᱁᱂᱃᱄᱅᱆᱇᱈᱉
  7248,
  // Ol Chiki ᱐᱑᱒᱓᱔᱕᱖᱗᱘᱙
  // Fullwidth (CJK context)
  65296,
  // Fullwidth ０１２３４５６７８９
  // Mathematical digit variants (Unicode math block)
  120782,
  // Mathematical Bold
  120792,
  // Mathematical Double-Struck
  120802,
  // Mathematical Sans-Serif
  120812,
  // Mathematical Sans-Serif Bold
  120822,
  // Mathematical Monospace
  // Other scripts
  66720,
  // Osmanya 𐒠𐒡𐒢𐒣𐒤𐒥𐒦𐒧𐒨𐒩
  68912,
  // Hanifi Rohingya 𐴰𐴱𐴲𐴳𐴴𐴵𐴶𐴷𐴸𐴹
  69734,
  // Brahmi 𑁦𑁧𑁨𑁩𑁪𑁫𑁬𑁭𑁮𑁯
  69872,
  // Sora Sompeng 𑃰𑃱𑃲𑃳𑃴𑃵𑃶𑃷𑃸𑃹
  69942,
  // Chakma 𑄶𑄷𑄸𑄹𑄺𑄻𑄼𑄽𑄾𑄿
  70096,
  // Sharada 𑇐𑇑𑇒𑇓𑇔𑇕𑇖𑇗𑇘𑇙
  70384,
  // Khudawadi 𑋰𑋱𑋲𑋳𑋴𑋵𑋶𑋷𑋸𑋹
  70736,
  // Newa 𑑐𑑑𑑒𑑓𑑔𑑕𑑖𑑗𑑘𑑙
  70864,
  // Tirhuta 𑓐𑓑𑓒𑓓𑓔𑓕𑓖𑓗𑓘𑓙
  71248,
  // Modi 𑙐𑙑𑙒𑙓𑙔𑙕𑙖𑙗𑙘𑙙
  71360,
  // Takri 𑛀𑛁𑛂𑛃𑛄𑛅𑛆𑛇𑛈𑛉
  71472,
  // Ahom 𑜰𑜱𑜲𑜳𑜴𑜵𑜶𑜷𑜸𑜹
  71904,
  // Warang Citi 𑣠𑣡𑣢𑣣𑣤𑣥𑣦𑣧𑣨𑣩
  72016,
  // Dives Akuru 𑥐𑥑𑥒𑥓𑥔𑥕𑥖𑥗𑥘𑥙
  72688,
  // Khitan Small Script 𑯰𑯱𑯲𑯳𑯴𑯵𑯶𑯷𑯸𑯹
  72784,
  // Bhaiksuki 𑱐𑱑𑱒𑱓𑱔𑱕𑱖𑱗𑱘𑱙
  73040,
  // Masaram Gondi 𑵐𑵑𑵒𑵓𑵔𑵕𑵖𑵗𑵘𑵙
  73120,
  // Gunjala Gondi 𑶠𑶡𑶢𑶣𑶤𑶥𑶦𑶧𑶨𑶩
  73552,
  // Kawi 𑽐𑽑𑽒𑽓𑽔𑽕𑽖𑽗𑽘𑽙
  92768,
  // Mro 𖩠𖩡𖩢𖩣𖩤𖩥𖩦𖩧𖩨𖩩
  92864,
  // Tangsa 𖫀𖫁𖫂𖫃𖫄𖫅𖫆𖫇𖫈𖫉
  93008,
  // Pahawh Hmong 𖭐𖭑𖭒𖭓𖭔𖭕𖭖𖭗𖭘𖭙
  123200,
  // Nyiakeng Puachue Hmong 𞅀𞅁𞅂𞅃𞅄𞅅𞅆𞅇𞅈𞅉
  123632,
  // Wancho 𞋰𞋱𞋲𞋳𞋴𞋵𞋶𞋷𞋸𞋹
  124144,
  // Nag Mundari 𞓰𞓱𞓲𞓳𞓴𞓵𞓶𞓷𞓸𞓹
  125264,
  // Adlam 𞥐𞥑𞥒𞥓𞥔𞥕𞥖𞥗𞥘𞥙
  130032
  // Segmented digit symbols 🯰🯱🯲🯳🯴🯵🯶🯷🯸🯹
];
var NOT_DIGIT = 255;
var HIGH_MAP = /* @__PURE__ */ new Map();
var LOW_MAX = 65535;
var LOW_MIN = 1632;
var TABLE_OFFSET = LOW_MIN;
var TABLE_SIZE = LOW_MAX - LOW_MIN + 1;
var TABLE = new Uint8Array(TABLE_SIZE).fill(NOT_DIGIT);
for (const zero of SCRIPT_ZEROS) {
  for (let d = 0; d < 10; d++) {
    const cp = zero + d;
    if (cp <= LOW_MAX) {
      TABLE[cp - TABLE_OFFSET] = d;
    } else {
      HIGH_MAP.set(cp, d);
    }
  }
}

// ../../node_modules/anynum/anynum.js
var CHAR_0 = 48;
var CHAR_9 = 57;
var CHAR_MINUS = 45;
var MINUS_SET = /* @__PURE__ */ new Set([8722, 65293, 65123]);
function anynum(str) {
  if (typeof str !== "string") return str;
  const len = str.length;
  if (len === 0) return str;
  let firstHit = -1;
  for (let i = 0; i < len; i++) {
    const cc = str.charCodeAt(i);
    if (cc >= CHAR_0 && cc <= CHAR_9 || cc === CHAR_MINUS) continue;
    if (cc < TABLE_OFFSET) {
      if (MINUS_SET.has(cc)) {
        firstHit = i;
        break;
      }
      continue;
    }
    if (cc >= 55296 && cc <= 56319) {
      if (i + 1 < len) {
        const low = str.charCodeAt(i + 1);
        if (low >= 56320 && low <= 57343) {
          const cp = 65536 + (cc - 55296 << 10) + (low - 56320);
          if (HIGH_MAP.has(cp)) {
            firstHit = i;
            break;
          }
        }
      }
      continue;
    }
    if (TABLE[cc - TABLE_OFFSET] !== NOT_DIGIT || MINUS_SET.has(cc)) {
      firstHit = i;
      break;
    }
  }
  if (firstHit === -1) return str;
  const chars = [];
  if (firstHit > 0) chars.push(str.slice(0, firstHit));
  for (let i = firstHit; i < len; i++) {
    const cc = str.charCodeAt(i);
    if (cc >= CHAR_0 && cc <= CHAR_9 || cc === CHAR_MINUS) {
      chars.push(str[i]);
      continue;
    }
    if (cc < TABLE_OFFSET) {
      chars.push(MINUS_SET.has(cc) ? "-" : str[i]);
      continue;
    }
    if (cc >= 55296 && cc <= 56319) {
      if (i + 1 < len) {
        const low = str.charCodeAt(i + 1);
        if (low >= 56320 && low <= 57343) {
          const cp = 65536 + (cc - 55296 << 10) + (low - 56320);
          const d2 = HIGH_MAP.get(cp);
          if (d2 !== void 0) {
            chars.push(String.fromCharCode(d2 + 48));
            i++;
            continue;
          }
        }
      }
      chars.push(str[i]);
      continue;
    }
    if (MINUS_SET.has(cc)) {
      chars.push("-");
      continue;
    }
    const d = TABLE[cc - TABLE_OFFSET];
    chars.push(d !== NOT_DIGIT ? String.fromCharCode(d + 48) : str[i]);
  }
  return chars.join("");
}
var anynum_default = anynum;

// ../../node_modules/strnum/strnum.js
var hexRegex = /^[-+]?0x[a-fA-F0-9]+$/;
var binRegex = /^0b[01]+$/;
var octRegex = /^0o[0-7]+$/;
var numRegex = /^([\-\+])?(0*)([0-9]*(\.[0-9]*)?)$/;
var consider = {
  hex: true,
  binary: false,
  octal: false,
  leadingZeros: true,
  decimalPoint: ".",
  eNotation: true,
  //skipLike: /regex/,
  infinity: "original",
  // "null", "infinity" (Infinity type), "string" ("Infinity" (the string literal))
  unicode: false
};
function toNumber(str, options = {}) {
  options = Object.assign({}, consider, options);
  if (!str || typeof str !== "string") return str;
  let trimmedStr = str.trim();
  if (trimmedStr.length === 0) return str;
  else if (options.skipLike !== void 0 && options.skipLike.test(trimmedStr)) return str;
  else if (trimmedStr === "0") return 0;
  if (options.unicode) {
    trimmedStr = anynum_default(trimmedStr);
    if (trimmedStr === "0") return 0;
  }
  if (options.hex && hexRegex.test(trimmedStr)) {
    return parse_int(trimmedStr, 16);
  } else if (options.binary && binRegex.test(trimmedStr)) {
    return parse_int(trimmedStr, 2);
  } else if (options.octal && octRegex.test(trimmedStr)) {
    return parse_int(trimmedStr, 8);
  } else if (!isFinite(trimmedStr)) {
    return handleInfinity(str, Number(trimmedStr), options);
  } else if (trimmedStr.includes("e") || trimmedStr.includes("E")) {
    return resolveEnotation(str, trimmedStr, options);
  } else {
    const match = numRegex.exec(trimmedStr);
    if (match) {
      const sign = match[1] || "";
      const leadingZeros = match[2];
      let numTrimmedByZeros = trimZeros(match[3]);
      const decimalAdjacentToLeadingZeros = sign ? (
        // 0., -00., 000.
        str[leadingZeros.length + 1] === "."
      ) : str[leadingZeros.length] === ".";
      if (!options.leadingZeros && (leadingZeros.length > 1 || leadingZeros.length === 1 && !decimalAdjacentToLeadingZeros)) {
        return str;
      } else {
        const num = Number(trimmedStr);
        const parsedStr = String(num);
        if (num === 0) return num;
        if (parsedStr.search(/[eE]/) !== -1) {
          if (options.eNotation) return num;
          else return str;
        } else if (trimmedStr.indexOf(".") !== -1) {
          if (parsedStr === "0") return num;
          else if (parsedStr === numTrimmedByZeros) return num;
          else if (parsedStr === `${sign}${numTrimmedByZeros}`) return num;
          else return str;
        }
        let n = leadingZeros ? numTrimmedByZeros : trimmedStr;
        if (leadingZeros) {
          return n === parsedStr || sign + n === parsedStr ? num : str;
        } else {
          return n === parsedStr || n === sign + parsedStr ? num : str;
        }
      }
    } else {
      return str;
    }
  }
}
var eNotationRegx = /^([-+])?(0*)(\d*(\.\d*)?[eE][-\+]?\d+)$/;
function resolveEnotation(str, trimmedStr, options) {
  if (!options.eNotation) return str;
  const notation = trimmedStr.match(eNotationRegx);
  if (notation) {
    let sign = notation[1] || "";
    const eChar = notation[3].indexOf("e") === -1 ? "E" : "e";
    const leadingZeros = notation[2];
    const eAdjacentToLeadingZeros = sign ? (
      // 0E.
      str[leadingZeros.length + 1] === eChar
    ) : str[leadingZeros.length] === eChar;
    if (leadingZeros.length > 1 && eAdjacentToLeadingZeros) return str;
    else if (leadingZeros.length === 1 && (notation[3].startsWith(`.${eChar}`) || notation[3][0] === eChar)) {
      return Number(trimmedStr);
    } else if (leadingZeros.length > 0) {
      if (options.leadingZeros && !eAdjacentToLeadingZeros) {
        trimmedStr = (notation[1] || "") + notation[3];
        return Number(trimmedStr);
      } else return str;
    } else {
      return Number(trimmedStr);
    }
  } else {
    return str;
  }
}
function trimZeros(numStr) {
  if (numStr && numStr.indexOf(".") !== -1) {
    numStr = numStr.replace(/0+$/, "");
    if (numStr === ".") numStr = "0";
    else if (numStr[0] === ".") numStr = "0" + numStr;
    else if (numStr[numStr.length - 1] === ".") numStr = numStr.substring(0, numStr.length - 1);
    return numStr;
  }
  return numStr;
}
function parse_int(numStr, base) {
  const str = numStr.trim();
  if (base === 2 || base === 8) numStr = str.substring(2);
  if (parseInt) return parseInt(numStr, base);
  else if (Number.parseInt) return Number.parseInt(numStr, base);
  else if (window && window.parseInt) return window.parseInt(numStr, base);
  else throw new Error("parseInt, Number.parseInt, window.parseInt are not supported");
}
function handleInfinity(str, num, options) {
  const isPositive = num === Infinity;
  switch (options.infinity.toLowerCase()) {
    case "null":
      return null;
    case "infinity":
      return num;
    // Return Infinity or -Infinity
    case "string":
      return isPositive ? "Infinity" : "-Infinity";
    case "original":
    default:
      return str;
  }
}

// ../../node_modules/fast-xml-parser/src/ignoreAttributes.js
function getIgnoreAttributesFn(ignoreAttributes) {
  if (typeof ignoreAttributes === "function") {
    return ignoreAttributes;
  }
  if (Array.isArray(ignoreAttributes)) {
    return (attrName) => {
      for (const pattern of ignoreAttributes) {
        if (typeof pattern === "string" && attrName === pattern) {
          return true;
        }
        if (pattern instanceof RegExp && pattern.test(attrName)) {
          return true;
        }
      }
    };
  }
  return () => false;
}

// ../../node_modules/path-expression-matcher/src/Expression.js
var Expression = class {
  /**
   * Create a new Expression
   * @param {string} pattern - Pattern string (e.g., "root.users.user", "..user[id]")
   * @param {Object} options - Configuration options
   * @param {string} options.separator - Path separator (default: '.')
   */
  constructor(pattern, options = {}, data) {
    this.pattern = pattern;
    this.separator = options.separator || ".";
    this.segments = this._parse(pattern);
    this.data = data;
    this._hasDeepWildcard = this.segments.some((seg) => seg.type === "deep-wildcard");
    this._hasAttributeCondition = this.segments.some((seg) => seg.attrName !== void 0);
    this._hasPositionSelector = this.segments.some((seg) => seg.position !== void 0);
  }
  /**
   * Parse pattern string into segments
   * @private
   * @param {string} pattern - Pattern to parse
   * @returns {Array} Array of segment objects
   */
  _parse(pattern) {
    const segments = [];
    let i = 0;
    let currentPart = "";
    while (i < pattern.length) {
      if (pattern[i] === this.separator) {
        if (i + 1 < pattern.length && pattern[i + 1] === this.separator) {
          if (currentPart.trim()) {
            segments.push(this._parseSegment(currentPart.trim()));
            currentPart = "";
          }
          segments.push({ type: "deep-wildcard" });
          i += 2;
        } else {
          if (currentPart.trim()) {
            segments.push(this._parseSegment(currentPart.trim()));
          }
          currentPart = "";
          i++;
        }
      } else {
        currentPart += pattern[i];
        i++;
      }
    }
    if (currentPart.trim()) {
      segments.push(this._parseSegment(currentPart.trim()));
    }
    return segments;
  }
  /**
   * Parse a single segment
   * @private
   * @param {string} part - Segment string (e.g., "user", "ns::user", "user[id]", "ns::user:first")
   * @returns {Object} Segment object
   */
  _parseSegment(part) {
    const segment = { type: "tag" };
    let bracketContent = null;
    let withoutBrackets = part;
    const bracketMatch = part.match(/^([^\[]+)(\[[^\]]*\])(.*)$/);
    if (bracketMatch) {
      withoutBrackets = bracketMatch[1] + bracketMatch[3];
      if (bracketMatch[2]) {
        const content = bracketMatch[2].slice(1, -1);
        if (content) {
          bracketContent = content;
        }
      }
    }
    let namespace = void 0;
    let tagAndPosition = withoutBrackets;
    if (withoutBrackets.includes("::")) {
      const nsIndex = withoutBrackets.indexOf("::");
      namespace = withoutBrackets.substring(0, nsIndex).trim();
      tagAndPosition = withoutBrackets.substring(nsIndex + 2).trim();
      if (!namespace) {
        throw new Error(`Invalid namespace in pattern: ${part}`);
      }
    }
    let tag = void 0;
    let positionMatch = null;
    if (tagAndPosition.includes(":")) {
      const colonIndex = tagAndPosition.lastIndexOf(":");
      const tagPart = tagAndPosition.substring(0, colonIndex).trim();
      const posPart = tagAndPosition.substring(colonIndex + 1).trim();
      const isPositionKeyword = ["first", "last", "odd", "even"].includes(posPart) || /^nth\(\d+\)$/.test(posPart);
      if (isPositionKeyword) {
        tag = tagPart;
        positionMatch = posPart;
      } else {
        tag = tagAndPosition;
      }
    } else {
      tag = tagAndPosition;
    }
    if (!tag) {
      throw new Error(`Invalid segment pattern: ${part}`);
    }
    segment.tag = tag;
    if (namespace) {
      segment.namespace = namespace;
    }
    if (bracketContent) {
      if (bracketContent.includes("=")) {
        const eqIndex = bracketContent.indexOf("=");
        segment.attrName = bracketContent.substring(0, eqIndex).trim();
        segment.attrValue = bracketContent.substring(eqIndex + 1).trim();
      } else {
        segment.attrName = bracketContent.trim();
      }
    }
    if (positionMatch) {
      const nthMatch = positionMatch.match(/^nth\((\d+)\)$/);
      if (nthMatch) {
        segment.position = "nth";
        segment.positionValue = parseInt(nthMatch[1], 10);
      } else {
        segment.position = positionMatch;
      }
    }
    return segment;
  }
  /**
   * Get the number of segments
   * @returns {number}
   */
  get length() {
    return this.segments.length;
  }
  /**
   * Check if expression contains deep wildcard
   * @returns {boolean}
   */
  hasDeepWildcard() {
    return this._hasDeepWildcard;
  }
  /**
   * Check if expression has attribute conditions
   * @returns {boolean}
   */
  hasAttributeCondition() {
    return this._hasAttributeCondition;
  }
  /**
   * Check if expression has position selectors
   * @returns {boolean}
   */
  hasPositionSelector() {
    return this._hasPositionSelector;
  }
  /**
   * Get string representation
   * @returns {string}
   */
  toString() {
    return this.pattern;
  }
};

// ../../node_modules/path-expression-matcher/src/ExpressionSet.js
var ExpressionSet = class {
  constructor() {
    this._byDepthAndTag = /* @__PURE__ */ new Map();
    this._wildcardByDepth = /* @__PURE__ */ new Map();
    this._deepWildcards = [];
    this._deepByTerminalTag = /* @__PURE__ */ new Map();
    this._patterns = /* @__PURE__ */ new Set();
    this._sealed = false;
  }
  /**
   * Add an Expression to the set.
   * Duplicate patterns (same pattern string) are silently ignored.
   *
   * @param {import('./Expression.js').default} expression - A pre-constructed Expression instance
   * @returns {this} for chaining
   * @throws {TypeError} if called after seal()
   *
   * @example
   * set.add(new Expression('root.users.user'));
   * set.add(new Expression('..script'));
   */
  add(expression) {
    if (this._sealed) {
      throw new TypeError(
        "ExpressionSet is sealed. Create a new ExpressionSet to add more expressions."
      );
    }
    if (this._patterns.has(expression.pattern)) return this;
    this._patterns.add(expression.pattern);
    if (expression.hasDeepWildcard()) {
      const lastSeg2 = expression.segments[expression.segments.length - 1];
      if (lastSeg2 && lastSeg2.type !== "deep-wildcard" && lastSeg2.tag !== "*") {
        const tag2 = lastSeg2.tag;
        if (!this._deepByTerminalTag.has(tag2)) this._deepByTerminalTag.set(tag2, []);
        this._deepByTerminalTag.get(tag2).push(expression);
      } else {
        this._deepWildcards.push(expression);
      }
      return this;
    }
    const depth = expression.length;
    const lastSeg = expression.segments[expression.segments.length - 1];
    const tag = lastSeg?.tag;
    if (!tag || tag === "*") {
      if (!this._wildcardByDepth.has(depth)) this._wildcardByDepth.set(depth, []);
      this._wildcardByDepth.get(depth).push(expression);
    } else {
      const key = `${depth}:${tag}`;
      if (!this._byDepthAndTag.has(key)) this._byDepthAndTag.set(key, []);
      this._byDepthAndTag.get(key).push(expression);
    }
    return this;
  }
  /**
   * Add multiple expressions at once.
   *
   * @param {import('./Expression.js').default[]} expressions - Array of Expression instances
   * @returns {this} for chaining
   *
   * @example
   * set.addAll([
   *   new Expression('root.users.user'),
   *   new Expression('root.config.setting'),
   * ]);
   */
  addAll(expressions) {
    for (const expr of expressions) this.add(expr);
    return this;
  }
  /**
   * Check whether a pattern string is already present in the set.
   *
   * @param {import('./Expression.js').default} expression
   * @returns {boolean}
   */
  has(expression) {
    return this._patterns.has(expression.pattern);
  }
  /**
   * Number of expressions in the set.
   * @type {number}
   */
  get size() {
    return this._patterns.size;
  }
  /**
   * Seal the set against further modifications.
   * Useful to prevent accidental mutations after config is built.
   * Calling add() or addAll() on a sealed set throws a TypeError.
   *
   * @returns {this}
   */
  seal() {
    this._sealed = true;
    return this;
  }
  /**
   * Whether the set has been sealed.
   * @type {boolean}
   */
  get isSealed() {
    return this._sealed;
  }
  /**
   * Test whether the matcher's current path matches any expression in the set.
   *
   * Evaluation order (cheapest → most expensive):
   *  1. Exact depth + tag bucket  — O(1) lookup, typically 0–2 expressions
   *  2. Depth-only wildcard bucket — O(1) lookup, rare
   *  3. Deep-wildcard list         — always checked, but usually small
   *
   * @param {import('./Matcher.js').default} matcher - Matcher instance (or readOnly view)
   * @returns {boolean} true if any expression matches the current path
   *
   * @example
   * if (stopNodes.matchesAny(matcher)) {
   *   // handle stop node
   * }
   */
  matchesAny(matcher) {
    return this.findMatch(matcher) !== null;
  }
  /**
  * Find and return the first Expression that matches the matcher's current path.
  *
  * Uses the same evaluation order as matchesAny (cheapest → most expensive):
  *  1. Exact depth + tag bucket
  *  2. Depth-only wildcard bucket
  *  3. Deep-wildcard list
  *
  * @param {import('./Matcher.js').default} matcher - Matcher instance (or readOnly view)
  * @returns {import('./Expression.js').default | null} the first matching Expression, or null
  *
  * @example
  * const expr = stopNodes.findMatch(matcher);
  * if (expr) {
  *   // access expr.config, expr.pattern, etc.
  * }
  */
  findMatch(matcher) {
    const depth = matcher.getDepth();
    const tag = matcher.getCurrentTag();
    const exactKey = `${depth}:${tag}`;
    const exactBucket = this._byDepthAndTag.get(exactKey);
    if (exactBucket) {
      for (let i = 0; i < exactBucket.length; i++) {
        if (matcher.matches(exactBucket[i])) return exactBucket[i];
      }
    }
    const wildcardBucket = this._wildcardByDepth.get(depth);
    if (wildcardBucket) {
      for (let i = 0; i < wildcardBucket.length; i++) {
        if (matcher.matches(wildcardBucket[i])) return wildcardBucket[i];
      }
    }
    const deepBucket = this._deepByTerminalTag.get(tag);
    if (deepBucket) {
      for (let i = 0; i < deepBucket.length; i++) {
        if (matcher.matches(deepBucket[i])) return deepBucket[i];
      }
    }
    for (let i = 0; i < this._deepWildcards.length; i++) {
      if (matcher.matches(this._deepWildcards[i])) return this._deepWildcards[i];
    }
    return null;
  }
};

// ../../node_modules/path-expression-matcher/src/Matcher.js
var MatcherView = class {
  /**
   * @param {Matcher} matcher - The parent Matcher instance to read from.
   */
  constructor(matcher) {
    this._matcher = matcher;
  }
  /**
   * Get the path separator used by the parent matcher.
   * @returns {string}
   */
  get separator() {
    return this._matcher.separator;
  }
  /**
   * Get current tag name.
   * @returns {string|undefined}
   */
  getCurrentTag() {
    const path4 = this._matcher.path;
    return path4.length > 0 ? path4[path4.length - 1].tag : void 0;
  }
  /**
   * Get current namespace.
   * @returns {string|undefined}
   */
  getCurrentNamespace() {
    const path4 = this._matcher.path;
    return path4.length > 0 ? path4[path4.length - 1].namespace : void 0;
  }
  /**
   * Get current node's attribute value.
   * @param {string} attrName
   * @returns {*}
   */
  getAttrValue(attrName) {
    const path4 = this._matcher.path;
    if (path4.length === 0) return void 0;
    return path4[path4.length - 1].values?.[attrName];
  }
  /**
   * Check if current node has an attribute.
   * @param {string} attrName
   * @returns {boolean}
   */
  hasAttr(attrName) {
    const path4 = this._matcher.path;
    if (path4.length === 0) return false;
    const current = path4[path4.length - 1];
    return current.values !== void 0 && attrName in current.values;
  }
  /**
   * Get the value of a "kept" attribute from the nearest ancestor (or
   * current node) that declared it via `push(tag, attrs, ns, { keep: [...] })`.
   * @param {string} attrName
   * @returns {*}
   */
  getAnyParentAttr(attrName) {
    return this._matcher.getAnyParentAttr(attrName);
  }
  /**
   * Check whether any ancestor (or the current node) kept the given
   * attribute via `push(tag, attrs, ns, { keep: [...] })`.
   * @param {string} attrName
   * @returns {boolean}
   */
  hasAnyParentAttr(attrName) {
    return this._matcher.hasAnyParentAttr(attrName);
  }
  /**
   * Get current node's sibling position (child index in parent).
   * @returns {number}
   */
  getPosition() {
    const path4 = this._matcher.path;
    if (path4.length === 0) return -1;
    return path4[path4.length - 1].position ?? 0;
  }
  /**
   * Get current node's repeat counter (occurrence count of this tag name).
   * @returns {number}
   */
  getCounter() {
    const path4 = this._matcher.path;
    if (path4.length === 0) return -1;
    return path4[path4.length - 1].counter ?? 0;
  }
  /**
   * Get current node's sibling index (alias for getPosition).
   * @returns {number}
   * @deprecated Use getPosition() or getCounter() instead
   */
  getIndex() {
    return this.getPosition();
  }
  /**
   * Get current path depth.
   * @returns {number}
   */
  getDepth() {
    return this._matcher.path.length;
  }
  /**
   * Get path as string.
   * @param {string} [separator] - Optional separator (uses default if not provided)
   * @param {boolean} [includeNamespace=true]
   * @returns {string}
   */
  toString(separator, includeNamespace = true) {
    return this._matcher.toString(separator, includeNamespace);
  }
  /**
   * Get path as array of tag names.
   * @returns {string[]}
   */
  toArray() {
    return this._matcher.path.map((n) => n.tag);
  }
  /**
   * Match current path against an Expression.
   * @param {Expression} expression
   * @returns {boolean}
   */
  matches(expression) {
    return this._matcher.matches(expression);
  }
  /**
   * Match any expression in the given set against the current path.
   * @param {ExpressionSet} exprSet
   * @returns {boolean}
   */
  matchesAny(exprSet) {
    return exprSet.matchesAny(this._matcher);
  }
};
var Matcher = class {
  /**
   * Create a new Matcher.
   * @param {Object} [options={}]
   * @param {string} [options.separator='.'] - Default path separator
   */
  constructor(options = {}) {
    this.separator = options.separator || ".";
    this.path = [];
    this.siblingStacks = [];
    this._pathStringCache = null;
    this._view = new MatcherView(this);
    this._keptAttrs = [];
  }
  /**
   * Push a new tag onto the path.
   * @param {string} tagName
   * @param {Object|null} [attrValues=null]
   * @param {string|null} [namespace=null]
   * @param {Object|null} [options=null]
   * @param {string[]} [options.keep] - Names of attributes (from attrValues)
   */
  push(tagName, attrValues = null, namespace = null, options = null) {
    this._pathStringCache = null;
    if (this.path.length > 0) {
      this.path[this.path.length - 1].values = void 0;
    }
    const currentLevel = this.path.length;
    if (!this.siblingStacks[currentLevel]) {
      this.siblingStacks[currentLevel] = /* @__PURE__ */ new Map();
    }
    const siblings = this.siblingStacks[currentLevel];
    const siblingKey = namespace ? `${namespace}:${tagName}` : tagName;
    const counter = siblings.get(siblingKey) || 0;
    let position = 0;
    for (const count of siblings.values()) {
      position += count;
    }
    siblings.set(siblingKey, counter + 1);
    const node = {
      tag: tagName,
      position,
      counter
    };
    if (namespace !== null && namespace !== void 0) {
      node.namespace = namespace;
    }
    if (attrValues !== null && attrValues !== void 0) {
      node.values = attrValues;
    }
    this.path.push(node);
    const depth = this.path.length;
    const keep = options !== null ? options.keep : null;
    if (keep !== null && keep !== void 0 && keep.length > 0 && attrValues) {
      for (let i = 0; i < keep.length; i++) {
        const name = keep[i];
        if (attrValues[name] !== void 0) {
          this._keptAttrs.push({ depth, name, value: attrValues[name] });
        }
      }
    }
  }
  /**
   * Pop the last tag from the path.
   * @returns {Object|undefined} The popped node
   */
  pop() {
    if (this.path.length === 0) return void 0;
    this._pathStringCache = null;
    const node = this.path.pop();
    if (this.siblingStacks.length > this.path.length + 1) {
      this.siblingStacks.length = this.path.length + 1;
    }
    const poppedDepth = this.path.length + 1;
    while (this._keptAttrs.length > 0 && this._keptAttrs[this._keptAttrs.length - 1].depth >= poppedDepth) {
      this._keptAttrs.pop();
    }
    return node;
  }
  /**
   * Update current node's attribute values.
   * Useful when attributes are parsed after push.
   * @param {Object} attrValues
   */
  updateCurrent(attrValues) {
    if (this.path.length > 0) {
      const current = this.path[this.path.length - 1];
      if (attrValues !== null && attrValues !== void 0) {
        current.values = attrValues;
      }
    }
  }
  /**
   * Get current tag name.
   * @returns {string|undefined}
   */
  getCurrentTag() {
    return this.path.length > 0 ? this.path[this.path.length - 1].tag : void 0;
  }
  /**
   * Get current namespace.
   * @returns {string|undefined}
   */
  getCurrentNamespace() {
    return this.path.length > 0 ? this.path[this.path.length - 1].namespace : void 0;
  }
  /**
   * Get current node's attribute value.
   * @param {string} attrName
   * @returns {*}
   */
  getAttrValue(attrName) {
    if (this.path.length === 0) return void 0;
    return this.path[this.path.length - 1].values?.[attrName];
  }
  /**
   * Check if current node has an attribute.
   * @param {string} attrName
   * @returns {boolean}
   */
  hasAttr(attrName) {
    if (this.path.length === 0) return false;
    const current = this.path[this.path.length - 1];
    return current.values !== void 0 && attrName in current.values;
  }
  /**
   * Get the value of a "kept" attribute from the nearest ancestor (or
   * current node) that declared it via `push(tag, attrs, ns, { keep: [...] })`.
   * Unlike getAttrValue(), this works regardless of how deep the path has
   * gone since the attribute was pushed — but only for attribute names that
   * were explicitly marked with `keep` at push time. Cost is proportional to
   * the number of currently-kept attributes (typically 0-3), not path depth.
   * @param {string} attrName
   * @returns {*} the value, or undefined if no ancestor kept this attribute
   */
  getAnyParentAttr(attrName) {
    const kept = this._keptAttrs;
    for (let i = kept.length - 1; i >= 0; i--) {
      if (kept[i].name === attrName) return kept[i].value;
    }
    return void 0;
  }
  /**
   * Check whether any ancestor (or the current node) kept the given
   * attribute via `push(tag, attrs, ns, { keep: [...] })`.
   * @param {string} attrName
   * @returns {boolean}
   */
  hasAnyParentAttr(attrName) {
    const kept = this._keptAttrs;
    for (let i = kept.length - 1; i >= 0; i--) {
      if (kept[i].name === attrName) return true;
    }
    return false;
  }
  /**
   * Get current node's sibling position (child index in parent).
   * @returns {number}
   */
  getPosition() {
    if (this.path.length === 0) return -1;
    return this.path[this.path.length - 1].position ?? 0;
  }
  /**
   * Get current node's repeat counter (occurrence count of this tag name).
   * @returns {number}
   */
  getCounter() {
    if (this.path.length === 0) return -1;
    return this.path[this.path.length - 1].counter ?? 0;
  }
  /**
   * Get current node's sibling index (alias for getPosition).
   * @returns {number}
   * @deprecated Use getPosition() or getCounter() instead
   */
  getIndex() {
    return this.getPosition();
  }
  /**
   * Get current path depth.
   * @returns {number}
   */
  getDepth() {
    return this.path.length;
  }
  /**
   * Get path as string.
   * @param {string} [separator] - Optional separator (uses default if not provided)
   * @param {boolean} [includeNamespace=true]
   * @returns {string}
   */
  toString(separator, includeNamespace = true) {
    const sep2 = separator || this.separator;
    const isDefault = sep2 === this.separator && includeNamespace === true;
    if (isDefault) {
      if (this._pathStringCache !== null) {
        return this._pathStringCache;
      }
      const result2 = this.path.map(
        (n) => n.namespace ? `${n.namespace}:${n.tag}` : n.tag
      ).join(sep2);
      this._pathStringCache = result2;
      return result2;
    }
    return this.path.map(
      (n) => includeNamespace && n.namespace ? `${n.namespace}:${n.tag}` : n.tag
    ).join(sep2);
  }
  /**
   * Get path as array of tag names.
   * @returns {string[]}
   */
  toArray() {
    return this.path.map((n) => n.tag);
  }
  /**
   * Reset the path to empty.
   */
  reset() {
    this._pathStringCache = null;
    this.path = [];
    this.siblingStacks = [];
    this._keptAttrs = [];
  }
  /**
   * Match current path against an Expression.
   * @param {Expression} expression
   * @returns {boolean}
   */
  matches(expression) {
    const segments = expression.segments;
    if (segments.length === 0) {
      return false;
    }
    if (expression.hasDeepWildcard()) {
      return this._matchWithDeepWildcard(segments);
    }
    return this._matchSimple(segments);
  }
  /**
   * @private
   */
  _matchSimple(segments) {
    if (this.path.length !== segments.length) {
      return false;
    }
    for (let i = 0; i < segments.length; i++) {
      if (!this._matchSegment(segments[i], this.path[i], i === this.path.length - 1)) {
        return false;
      }
    }
    return true;
  }
  /**
   * @private
   */
  _matchWithDeepWildcard(segments) {
    let pathIdx = this.path.length - 1;
    let segIdx = segments.length - 1;
    while (segIdx >= 0 && pathIdx >= 0) {
      const segment = segments[segIdx];
      if (segment.type === "deep-wildcard") {
        segIdx--;
        if (segIdx < 0) {
          return true;
        }
        const nextSeg = segments[segIdx];
        let found = false;
        for (let i = pathIdx; i >= 0; i--) {
          if (this._matchSegment(nextSeg, this.path[i], i === this.path.length - 1)) {
            pathIdx = i - 1;
            segIdx--;
            found = true;
            break;
          }
        }
        if (!found) {
          return false;
        }
      } else {
        if (!this._matchSegment(segment, this.path[pathIdx], pathIdx === this.path.length - 1)) {
          return false;
        }
        pathIdx--;
        segIdx--;
      }
    }
    return segIdx < 0;
  }
  /**
   * @private
   */
  _matchSegment(segment, node, isCurrentNode) {
    if (segment.tag !== "*" && segment.tag !== node.tag) {
      return false;
    }
    if (segment.namespace !== void 0) {
      if (segment.namespace !== "*" && segment.namespace !== node.namespace) {
        return false;
      }
    }
    if (segment.attrName !== void 0) {
      if (!isCurrentNode) {
        return false;
      }
      if (!node.values || !(segment.attrName in node.values)) {
        return false;
      }
      if (segment.attrValue !== void 0) {
        if (String(node.values[segment.attrName]) !== String(segment.attrValue)) {
          return false;
        }
      }
    }
    if (segment.position !== void 0) {
      if (!isCurrentNode) {
        return false;
      }
      const counter = node.counter ?? 0;
      if (segment.position === "first" && counter !== 0) {
        return false;
      } else if (segment.position === "odd" && counter % 2 !== 1) {
        return false;
      } else if (segment.position === "even" && counter % 2 !== 0) {
        return false;
      } else if (segment.position === "nth" && counter !== segment.positionValue) {
        return false;
      }
    }
    return true;
  }
  /**
   * Match any expression in the given set against the current path.
   * @param {ExpressionSet} exprSet
   * @returns {boolean}
   */
  matchesAny(exprSet) {
    return exprSet.matchesAny(this);
  }
  /**
   * Create a snapshot of current state.
   * @returns {Object}
   */
  snapshot() {
    return {
      path: this.path.map((node) => ({ ...node })),
      siblingStacks: this.siblingStacks.map((map) => new Map(map)),
      keptAttrs: this._keptAttrs.map((entry) => ({ ...entry }))
    };
  }
  /**
   * Restore state from snapshot.
   * @param {Object} snapshot
   */
  restore(snapshot) {
    this._pathStringCache = null;
    this.path = snapshot.path.map((node) => ({ ...node }));
    this.siblingStacks = snapshot.siblingStacks.map((map) => new Map(map));
    this._keptAttrs = (snapshot.keptAttrs || []).map((entry) => ({ ...entry }));
  }
  /**
   * Return the read-only {@link MatcherView} for this matcher.
   *
   * The same instance is returned on every call — no allocation occurs.
   * It always reflects the current parser state and is safe to pass to
   * user callbacks without risk of accidental mutation.
   *
   * @returns {MatcherView}
   *
   * @example
   * const view = matcher.readOnly();
   * // pass view to callbacks — it stays in sync automatically
   * view.matches(expr);       // ✓
   * view.getCurrentTag();     // ✓
   * // view.push(...)         // ✗ method does not exist — caught by TypeScript
   */
  readOnly() {
    return this._view;
  }
};

// ../../node_modules/is-unsafe/src/contexts/html.js
var HTML_PATTERNS = [
  {
    id: "html-script-open",
    description: "<script opening tag",
    pattern: /<script[\s>/]/i
  },
  {
    id: "html-script-close",
    description: "</script closing tag",
    pattern: /<\/script[\s>]/i
  },
  {
    id: "html-javascript-protocol",
    description: "javascript: URI scheme (with optional whitespace/encoding)",
    // Handles j&#x61;vascript:, j\u0061vascript:, and whitespace variants
    pattern: /j[\t\n\r ]*a[\t\n\r ]*v[\t\n\r ]*a[\t\n\r ]*s[\t\n\r ]*c[\t\n\r ]*r[\t\n\r ]*i[\t\n\r ]*p[\t\n\r ]*t[\t\n\r ]*:/i
  },
  {
    id: "html-vbscript-protocol",
    description: "vbscript: URI scheme",
    pattern: /vbscript[\t\n\r ]*:/i
  },
  {
    id: "html-data-html",
    description: "data:text/html URI \u2014 can execute scripts in browsers",
    pattern: /data[\t\n\r ]*:[\t\n\r ]*text\/html/i
  },
  {
    id: "html-data-xhtml",
    description: "data:application/xhtml+xml URI",
    pattern: /data[\t\n\r ]*:[\t\n\r ]*application\/xhtml/i
  },
  {
    id: "html-data-svg",
    description: "data:image/svg+xml URI \u2014 can execute scripts",
    pattern: /data[\t\n\r ]*:[\t\n\r ]*image\/svg\+xml/i
  },
  {
    id: "html-inline-event-handler",
    description: "Inline event handler attributes: onclick=, onerror=, onload=, etc.",
    // \bon ensures we match a word boundary so "phonetic=" is not caught
    pattern: /\bon\w{1,30}\s*=/i
  },
  {
    id: "html-entity-obfuscated-script",
    description: "HTML-entity-encoded <script (e.g. &#x3C;script or &lt;script)",
    // Entities include optional trailing semicolon: &#x3C; or &#x3C (both valid in HTML5)
    pattern: /(?:&#x0*3[Cc];?|&#0*60;?|&lt;)\s*script/i
  },
  {
    id: "html-entity-obfuscated-javascript",
    description: 'HTML-entity-encoded javascript: (partial \u2014 catches common &#106; or &#x6a; for "j")',
    pattern: /(?:&#x0*6[Aa];?|&#0*106;?)\s*(?:&#x0*61;?|a)[\s\S]{0,80}script\s*:/i
  },
  {
    id: "html-style-expression",
    description: "CSS expression() \u2014 IE-era code execution in style attributes",
    pattern: /style[\s\S]{0,20}expression\s*\(/i
  },
  {
    id: "html-object-embed",
    description: "<object or <embed tags that can load active content",
    pattern: /<(?:object|embed)[\s>/]/i
  },
  {
    id: "html-base-tag",
    description: "<base href= \u2014 can hijack all relative URLs on a page",
    pattern: /<base[\s>]/i
  },
  {
    id: "html-meta-refresh",
    description: '<meta http-equiv="refresh" \u2014 can redirect users',
    pattern: /<meta[\s\S]{0,40}http-equiv[\s\S]{0,20}refresh/i
  },
  {
    id: "html-srcdoc",
    description: "srcdoc= attribute on iframes \u2014 embeds HTML that can run scripts",
    pattern: /srcdoc\s*=/i
  },
  {
    id: "html-iframe",
    description: "<iframe tag",
    pattern: /<iframe[\s>/]/i
  },
  {
    id: "html-form",
    description: "<form tag \u2014 can be used for phishing / credential harvesting injection",
    pattern: /<form[\s>/]/i
  }
];
var html_default = HTML_PATTERNS;

// ../../node_modules/is-unsafe/src/contexts/xml.js
var XML_PATTERNS = [
  {
    id: "xml-cdata-injection",
    description: "CDATA section injection: <![CDATA[ breaks out of text node context",
    pattern: /<!\[CDATA\[/i
  },
  {
    id: "xml-cdata-close",
    description: "CDATA close sequence: ]]> can terminate an enclosing CDATA section",
    pattern: /\]\]>/
  },
  {
    id: "xml-processing-instruction",
    description: "XML processing instruction: <?xml-stylesheet or <?php etc.",
    pattern: /<\?(?:xml[\- ]|php|asp)/i
  },
  {
    id: "xml-doctype-injection",
    description: "DOCTYPE declaration embedded in content \u2014 can define entities",
    // Match <!DOCTYPE followed by end-of-string, whitespace, or [ (internal subset)
    pattern: /<!DOCTYPE(?:[\s[]|$)/i
  },
  {
    id: "xml-entity-system",
    description: "SYSTEM keyword \u2014 used in external entity declarations (XXE)",
    pattern: /\bSYSTEM\s+["']/i
  },
  {
    id: "xml-entity-public",
    description: "PUBLIC keyword \u2014 used in external entity declarations (XXE)",
    pattern: /\bPUBLIC\s+["']/i
  },
  {
    id: "xml-entity-declaration",
    description: "<!ENTITY declaration \u2014 defines entities, potential XXE or entity expansion",
    pattern: /<!ENTITY[\s%]/i
  },
  {
    id: "xml-billion-laughs",
    description: "Entity reference chaining / billion laughs: repeated &eX; style references",
    // Heuristic: 3+ consecutive entity refs suggests expansion attack
    pattern: /(?:&\w{1,20};){3,}/
  },
  {
    id: "xml-namespace-confusion",
    description: "xmlns: attribute injection \u2014 can redefine namespaces to confuse parsers",
    pattern: /\bxmlns\s*(?::\w{1,40})?\s*=/i
  },
  {
    id: "xml-comment-injection",
    description: "<!-- comment injection \u2014 can hide content from some parsers",
    pattern: /<!--/
  },
  {
    id: "xml-comment-close",
    description: "--> closes an enclosing XML comment",
    pattern: /-->/
  },
  {
    id: "xml-pi-close",
    description: "?> closes an enclosing processing instruction",
    pattern: /\?>/
  }
];
var xml_default = XML_PATTERNS;

// ../../node_modules/is-unsafe/src/contexts/svg.js
var SVG_PATTERNS = [
  {
    id: "svg-script-element",
    description: "<script element inside SVG executes JavaScript",
    pattern: /<script[\s>/]/i
  },
  {
    id: "svg-xlink-href-javascript",
    description: "xlink:href with javascript: \u2014 classic SVG XSS via <a> or <use>",
    pattern: /xlink\s*:\s*href\s*=\s*["']?\s*javascript\s*:/i
  },
  {
    id: "svg-href-javascript",
    description: "href= with javascript: in SVG context (<a>, <animate>, etc.)",
    pattern: /href\s*=\s*["']?\s*javascript\s*:/i
  },
  {
    id: "svg-foreignobject",
    description: "<foreignObject embeds HTML inside SVG \u2014 can execute scripts",
    pattern: /<foreignObject[\s>/]/i
  },
  {
    id: "svg-use-external",
    description: "<use xlink:href or href pointing to external resource (non-fragment URL)",
    // Match <use with href= where the value starts with a non-# character (external URL)
    // [\"'][^#] catches quoted values not starting with #; [^\"'#\s>] catches unquoted
    pattern: /<use[\s\S]{0,60}(?:xlink\s*:\s*)?href\s*=\s*(?:["'][^#]|[^"'#\s>])/i
  },
  {
    id: "svg-animate-href",
    description: '<animate attributeName="href" \u2014 can dynamically change href to javascript:',
    pattern: /<animate[\s\S]{0,80}attributeName\s*=\s*["'][\s]*href["']/i
  },
  {
    id: "svg-animate-xlinkhref",
    description: '<animate attributeName="xlink:href"',
    pattern: /<animate[\s\S]{0,80}attributeName\s*=\s*["'][\s]*xlink\s*:\s*href["']/i
  },
  {
    id: "svg-set-javascript",
    description: '<set to="javascript:..." \u2014 sets an attribute to a javascript: URI',
    pattern: /<set[\s\S]{0,80}to\s*=\s*["']?\s*javascript\s*:/i
  },
  {
    id: "svg-event-handler",
    description: "SVG-specific event handler attributes: onload=, onerror=, onactivate=, etc.",
    pattern: /\bon(?:load|error|activate|begin|end|repeat|focus|blur|click|mouse\w{1,20}|key\w{1,20})\s*=/i
  },
  {
    id: "svg-handler-generic",
    description: "Generic on* handler catch-all for SVG attributes",
    pattern: /\bon\w{1,30}\s*=/i
  },
  {
    id: "svg-filter-feimage",
    description: "<feImage href= \u2014 filter primitive that can load external resources",
    pattern: /<feImage[\s\S]{0,80}(?:xlink\s*:\s*)?href\s*=/i
  },
  {
    id: "svg-image-external",
    description: "<image xlink:href with http/https or javascript protocol",
    pattern: /<image[\s\S]{0,80}(?:xlink\s*:\s*)?href\s*=\s*["']?\s*(?:https?|javascript)\s*:/i
  },
  {
    id: "svg-style-javascript",
    description: "style= attribute containing javascript: (e.g. background:url(javascript:...))",
    pattern: /style\s*=[\s\S]{0,60}javascript\s*:/i
  }
];
var svg_default = SVG_PATTERNS;

// ../../node_modules/is-unsafe/src/contexts/sql.js
var SQL_PATTERNS = [
  {
    id: "sql-block-comment-open",
    description: "SQL block comment open: /* ... */ \u2014 unusual in legitimate user text",
    pattern: /\/\*/
  },
  {
    id: "sql-union-select",
    description: "UNION SELECT \u2014 most common SQL injection aggregation attack",
    pattern: /\bUNION\s{1,20}(?:ALL\s{1,20})?SELECT\b/i
  },
  {
    id: "sql-drop-table",
    description: "DROP TABLE \u2014 destructive DDL injection",
    pattern: /\bDROP\s{1,20}TABLE\b/i
  },
  {
    id: "sql-drop-database",
    description: "DROP DATABASE \u2014 destructive DDL injection",
    pattern: /\bDROP\s{1,20}DATABASE\b/i
  },
  {
    id: "sql-insert-into",
    description: "INSERT INTO \u2014 data injection",
    pattern: /\bINSERT\s{1,20}INTO\b/i
  },
  {
    id: "sql-delete-from",
    description: "DELETE FROM \u2014 data deletion injection",
    pattern: /\bDELETE\s{1,20}FROM\b/i
  },
  {
    id: "sql-update-set",
    description: "UPDATE ... SET \u2014 data modification injection",
    // Allows arbitrary content between UPDATE and SET (table name, alias, etc.)
    pattern: /\bUPDATE\b[\s\S]{1,60}\bSET\b/i
  },
  {
    id: "sql-exec-xp",
    description: "EXEC xp_ \u2014 MSSQL extended stored procedure execution",
    pattern: /\bEXEC(?:UTE)?\s{1,20}xp_/i
  },
  {
    id: "sql-tautology-string",
    description: `Classic string tautology: ' OR '1'='1 or " OR "1"="1"`,
    // Last quote is optional — injection may truncate it: ' OR '1'='1--
    pattern: /'\s{0,10}OR\s{0,10}'[^']{0,20}'\s*=\s*'[^']{0,20}/i
  },
  {
    id: "sql-tautology-numeric",
    description: "Numeric tautology: OR 1=1",
    pattern: /\bOR\s{1,10}1\s*=\s*1\b/i
  },
  {
    id: "sql-always-true-zero",
    description: "Numeric tautology: OR 0=0",
    pattern: /\bOR\s{1,10}0\s*=\s*0\b/i
  },
  {
    id: "sql-sleep-benchmark",
    description: "Time-based blind injection: SLEEP() or BENCHMARK()",
    pattern: /\b(?:SLEEP|BENCHMARK)\s*\(/i
  },
  {
    id: "sql-waitfor-delay",
    description: "MSSQL time-based blind injection: WAITFOR DELAY",
    pattern: /\bWAITFOR\s{1,20}DELAY\b/i
  },
  {
    id: "sql-char-function",
    description: "CHAR() function \u2014 used to obfuscate injected strings",
    pattern: /\bCHAR\s*\(\s*\d{1,3}/i
  },
  {
    id: "sql-information-schema",
    description: "INFORMATION_SCHEMA \u2014 reconnaissance query for table/column enumeration",
    pattern: /\bINFORMATION_SCHEMA\b/i
  }
];
var sql_default = SQL_PATTERNS;

// ../../node_modules/is-unsafe/src/contexts/sql-strict.js
var SQL_STRICT_EXTRA = [
  {
    id: "sql-line-comment",
    description: "SQL line comment: -- followed by whitespace or end of string",
    pattern: /--(?:\s|$)/
  },
  {
    id: "sql-stacked-query",
    description: "Stacked queries: semicolon immediately followed by a SQL keyword",
    pattern: /;\s{0,10}(?:SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|EXEC)\b/i
  },
  {
    id: "sql-hex-encoding",
    description: "Hex-encoded string injection: 0x41414141 style (MySQL)",
    pattern: /\b0x[0-9a-f]{4,}/i
  }
];
var SQL_STRICT_PATTERNS = [...sql_default, ...SQL_STRICT_EXTRA];
var sql_strict_default = SQL_STRICT_PATTERNS;

// ../../node_modules/is-unsafe/src/contexts/shell.js
var SHELL_PATTERNS = [
  {
    id: "shell-path-traversal-unix",
    description: "Unix path traversal: ../  \u2014 climbing the directory tree",
    pattern: /\.\.\//
  },
  {
    id: "shell-path-traversal-windows",
    description: "Windows path traversal: ..\\ \u2014 climbing the directory tree",
    pattern: /\.\.\\/
  },
  {
    id: "shell-path-traversal-encoded",
    description: "URL-encoded path traversal: %2e%2e or %2f variants",
    pattern: /%2e%2e|%2f\.\.|\.\.%2f/i
  },
  {
    id: "shell-null-byte",
    description: "Null byte injection: \\x00 or %00 \u2014 truncates strings in C-backed functions",
    pattern: /\x00|%00/
  },
  {
    id: "shell-semicolon",
    description: "Semicolon command separator: cmd1; cmd2",
    pattern: /;/
  },
  {
    id: "shell-pipe",
    description: "Pipe operator: cmd1 | cmd2",
    pattern: /\|/
  },
  {
    id: "shell-and-operator",
    description: "AND operator: cmd1 && cmd2",
    pattern: /&&/
  },
  {
    id: "shell-or-operator",
    description: "OR operator: cmd1 || cmd2",
    pattern: /\|\|/
  },
  {
    id: "shell-backtick",
    description: "Backtick command substitution: `cmd`",
    pattern: /`/
  },
  {
    id: "shell-dollar-paren",
    description: "Dollar-paren command substitution: $(cmd)",
    pattern: /\$\(/
  },
  {
    id: "shell-dollar-brace",
    description: "Dollar-brace variable expansion: ${var} \u2014 can be abused for injection",
    pattern: /\$\{/
  },
  {
    id: "shell-redirect-out",
    description: "Output redirection: cmd > file or cmd >> file",
    pattern: />{1,2}/
  },
  {
    id: "shell-redirect-in",
    description: "Input redirection: cmd < file",
    pattern: /</
  },
  {
    id: "shell-newline-injection",
    description: "Newline injection: \\n or \\r \u2014 can inject new shell commands",
    pattern: /[\n\r]/
  },
  {
    id: "shell-glob-star",
    description: "Glob expansion: * or ? \u2014 can expand to unintended files",
    // Only flag when combined with path separators to reduce false positives
    pattern: /[/\\][*?]/
  },
  {
    id: "shell-absolute-root",
    description: "Absolute root path injection: string starting with / or \\ (Windows UNC)",
    pattern: /^(?:\/|\\\\)/
  },
  {
    id: "shell-windows-drive",
    description: "Windows drive letter path injection: C:\\ or D:/",
    pattern: /^[a-zA-Z]:[/\\]/
  },
  {
    id: "shell-curl-wget",
    description: "curl/wget with URL or flags \u2014 can exfiltrate data or download payloads",
    // Require a URL scheme (http/https/ftp) or a flag (-) to reduce false positives
    // "curl is a tool" won't match; "curl http://..." or "curl -s ..." will
    pattern: /\b(?:curl|wget)\s+(?:https?:\/\/|ftp:\/\/|-)/i
  }
];
var shell_default = SHELL_PATTERNS;

// ../../node_modules/is-unsafe/src/contexts/redos.js
var REDOS_PATTERNS = [
  {
    id: "redos-nested-quantifier-plus",
    description: "Nested + quantifier inside a group with outer quantifier: (a+)+, (.+b)*, etc.",
    // Matches any group containing a + quantifier, with an outer * or + — catches (a+)+, (.+b)*, etc.
    pattern: /\([^)]*\+[^)]*\)[+*]/
  },
  {
    id: "redos-nested-quantifier-star",
    description: "Nested * quantifier: (a*)* or (a*)+ \u2014 catastrophic backtracking",
    pattern: /\([^)]*\*[^)]*\)[*+]/
  },
  {
    id: "redos-nested-groups",
    description: "Doubly nested quantified groups: ((a+)+) \u2014 guaranteed catastrophic",
    pattern: /\(\([^)]{0,40}\)[+*]\)[+*]/
  },
  {
    id: "redos-alternation-overlap",
    description: "Overlapping alternation under quantifier: (a|a)+ \u2014 ambiguous NFA paths",
    // Detect repeated identical alternatives under a quantifier
    pattern: /\(([^|()]{1,20})\|(?:\1)(?:\|[^|()]{1,20}){0,5}\)[+*?]{1,2}/
  },
  {
    id: "redos-star-plus-concat",
    description: "(x*x)+ pattern \u2014 triggers super-linear backtracking",
    pattern: /\([^)]{0,10}\*[^)]{0,10}\)[+*]/
  },
  {
    id: "redos-dot-star-greedy",
    description: "(.*){n,} or (.+){n,} \u2014 repeated greedy dot quantifiers",
    pattern: /\(\.[*+]\)\{?\d/
  },
  {
    id: "redos-large-repetition",
    description: "Very large fixed or range repetition count {1000,} or {1000,n} \u2014 denial of service via backtracking",
    // Matches { followed by 4+ digits (≥1000), then optional ,digits }
    pattern: /\{\d{4,}(?:,\d*)?\}/
  },
  {
    id: "redos-catastrophic-alternation",
    description: "Long alternation with many similar branches \u2014 polynomial backtracking risk",
    // Heuristic: 10+ pipe-separated alternatives in a single group
    pattern: /\([^)]{0,200}(?:\|[^|)]{0,50}){9,}\)/
  }
];
var redos_default = REDOS_PATTERNS;

// ../../node_modules/is-unsafe/src/contexts/nosql.js
var sep = `["'\\s]*:`;
var NOSQL_PATTERNS = [
  // ─── MongoDB $ operator injection ────────────────────────────────────────
  {
    id: "nosql-where-operator",
    description: "$where \u2014 executes arbitrary JavaScript server-side in MongoDB",
    pattern: new RegExp(`\\$where${sep}`, "i")
  },
  {
    id: "nosql-ne-operator",
    description: '$ne \u2014 "not equal" operator used to bypass equality checks',
    pattern: new RegExp(`\\$ne${sep}`, "i")
  },
  {
    id: "nosql-gt-operator",
    description: '$gt \u2014 "greater than" used to bypass password/value checks',
    pattern: new RegExp(`\\$gte?${sep}`, "i")
  },
  {
    id: "nosql-lt-operator",
    description: '$lt / $lte \u2014 "less than" bypass variants',
    pattern: new RegExp(`\\$lte?${sep}`, "i")
  },
  {
    id: "nosql-regex-operator",
    description: "$regex \u2014 can be used to extract data character by character (blind injection)",
    pattern: new RegExp(`\\$regex${sep}`, "i")
  },
  {
    id: "nosql-or-operator",
    description: "$or \u2014 logical OR; used to create always-true conditions",
    pattern: new RegExp(`\\$or${sep}\\s*\\[`, "i")
  },
  {
    id: "nosql-and-operator",
    description: "$and \u2014 logical AND operator injection",
    pattern: new RegExp(`\\$and${sep}\\s*\\[`, "i")
  },
  {
    id: "nosql-nor-operator",
    description: "$nor \u2014 logical NOR operator injection",
    pattern: new RegExp(`\\$nor${sep}\\s*\\[`, "i")
  },
  {
    id: "nosql-exists-operator",
    description: "$exists \u2014 can enumerate fields to determine schema",
    pattern: new RegExp(`\\$exists${sep}`, "i")
  },
  {
    id: "nosql-in-operator",
    description: "$in \u2014 matches any value in a list; can enumerate values",
    pattern: new RegExp(`\\$in${sep}\\s*\\[`, "i")
  },
  {
    id: "nosql-expr-operator",
    description: "$expr \u2014 allows aggregation expressions in queries (MongoDB 3.6+)",
    pattern: new RegExp(`\\$expr${sep}`, "i")
  },
  {
    id: "nosql-function-operator",
    description: "$function \u2014 executes arbitrary JavaScript in MongoDB 4.4+",
    pattern: new RegExp(`\\$function${sep}`, "i")
  },
  {
    id: "nosql-accumulator-operator",
    description: "$accumulator \u2014 custom aggregation with arbitrary JS execution",
    pattern: new RegExp(`\\$accumulator${sep}`, "i")
  },
  // ─── Prototype pollution ─────────────────────────────────────────────────
  {
    id: "nosql-proto-pollution",
    description: "__proto__ \u2014 prototype pollution via object key injection",
    pattern: /__proto__/
  },
  {
    id: "nosql-constructor-prototype",
    description: "constructor.prototype \u2014 alternative prototype pollution vector (dot notation or JSON key)",
    // Matches dot-notation (obj.constructor.prototype) and JSON key adjacency
    // ("constructor": {"prototype": ...})
    pattern: /constructor[\s"':.,{\[]*prototype/i
  },
  {
    id: "nosql-proto-bracket",
    description: '["__proto__"] \u2014 bracket-notation prototype pollution',
    pattern: /\[["']__proto__["']\]/
  }
];
var nosql_default = NOSQL_PATTERNS;

// ../../node_modules/is-unsafe/src/contexts/log.js
var LOG_PATTERNS = [
  // ─── CRLF / newline injection ─────────────────────────────────────────────
  {
    id: "log-crlf-injection",
    description: "CRLF injection: literal \\r or \\n embeds fake log lines",
    pattern: /[\r\n]/
  },
  {
    id: "log-url-encoded-crlf",
    description: "URL-encoded CRLF: %0d, %0a, %0D, %0A \u2014 decoded by some log parsers",
    pattern: /%0[dDaA]/
  },
  {
    id: "log-unicode-newline",
    description: "Unicode newline variants: U+2028 (line separator), U+2029 (paragraph separator)",
    pattern: /[\u2028\u2029]/
  },
  // ─── Log4Shell / JNDI injection (CVE-2021-44228) ─────────────────────────
  {
    id: "log-log4shell-jndi",
    description: "Log4Shell: ${jndi:...} triggers remote code execution in Apache Log4j",
    pattern: /\$\{jndi\s*:/i
  },
  {
    id: "log-log4shell-obfuscated",
    description: "Obfuscated Log4Shell: ${::-j}... lookup-bypass prefix used to evade WAF detection",
    // ${::- is the Log4j lookup-bypass escape sequence; presence alone is suspicious
    pattern: /\$\{::-/
  },
  {
    id: "log-log4j-lookup",
    description: "Log4j lookup syntax: ${env:...}, ${sys:...}, ${ctx:...} \u2014 data exfiltration",
    pattern: /\$\{(?:env|sys|ctx|main|map|sd|web|docker|k8s|spring)\s*:/i
  },
  // ─── Server-Side Template Injection (SSTI) in log messages ───────────────
  {
    id: "log-ssti-double-brace",
    description: "SSTI double-brace: {{expression}} \u2014 Jinja2, Twig, Handlebars, etc.",
    pattern: /\{\{[\s\S]{0,80}\}\}/
  },
  {
    id: "log-ssti-hash-brace",
    description: "SSTI hash-brace: #{expression} \u2014 Thymeleaf, Velocity, Ruby ERB",
    pattern: /#\{[\s\S]{0,80}\}/
  },
  {
    id: "log-ssti-dollar-brace",
    description: "SSTI/EL injection: ${expression with operators or method calls} \u2014 JSP EL, Freemarker, SpEL",
    // Require that the ${...} content looks like an expression, not a plain variable name.
    // Flags if the content contains: . ( * + operators, or known SSTI keywords.
    // This avoids flagging ${PATH}, ${HOME} etc. (plain shell variables).
    pattern: /\$\{[^}]*(?:\.|\(|\*|\+|\bclass\b|\bruntime\b|\bprocess\b|\bexec\b)[^}]{0,80}\}/i
  },
  {
    id: "log-ssti-percent-tag",
    description: "SSTI ERB/ASP tag: <%= expression %> \u2014 Ruby ERB, ASP",
    pattern: /<%=[\s\S]{0,80}%>/
  },
  // ─── Null byte ────────────────────────────────────────────────────────────
  {
    id: "log-null-byte",
    description: "Null byte: \\x00 or %00 \u2014 can truncate log entries in C-backed loggers",
    pattern: /\x00|%00/
  },
  // ─── ANSI escape injection ────────────────────────────────────────────────
  {
    id: "log-ansi-escape",
    description: "ANSI escape sequence: ESC[ \u2014 can manipulate terminal output when logs are tailed",
    pattern: /\x1b\[/
  }
];
var log_default = LOG_PATTERNS;

// ../../node_modules/is-unsafe/src/registry.js
var CONTEXT_REGISTRY = {
  HTML: html_default,
  XML: xml_default,
  SVG: svg_default,
  SQL: sql_default,
  "SQL-STRICT": sql_strict_default,
  SHELL: shell_default,
  REDOS: redos_default,
  NOSQL: nosql_default,
  LOG: log_default
};
var registry_default = CONTEXT_REGISTRY;
var VALID_CONTEXTS = Object.freeze(
  Object.fromEntries(Object.keys(CONTEXT_REGISTRY).map((k) => [k, k]))
);

// ../../node_modules/is-unsafe/src/index.js
function assertString(value) {
  if (typeof value !== "string") {
    throw new TypeError(
      `is-unsafe: first argument must be a string, got ${typeof value}`
    );
  }
}
function assertContext(context) {
  if (context instanceof RegExp) return;
  if (typeof context === "string") {
    if (!registry_default[context]) {
      throw new TypeError(
        `is-unsafe: unknown context "${context}". Valid contexts: ${Object.keys(VALID_CONTEXTS).join(", ")}`
      );
    }
    return;
  }
  if (Array.isArray(context)) {
    if (context.length === 0) {
      throw new TypeError("is-unsafe: context array must not be empty");
    }
    for (const c of context) {
      if (typeof c !== "string" || !registry_default[c]) {
        throw new TypeError(
          `is-unsafe: unknown context "${c}" in array. Valid contexts: ${Object.keys(VALID_CONTEXTS).join(", ")}`
        );
      }
    }
    return;
  }
  throw new TypeError(
    `is-unsafe: second argument must be a context string, array of context strings, or RegExp. Got: ${typeof context}`
  );
}
function matchContext(value, contextName) {
  const patterns = registry_default[contextName];
  for (const rule of patterns) {
    if (rule.pattern.test(value)) {
      return { context: contextName, id: rule.id, description: rule.description, pattern: rule.pattern };
    }
  }
  return null;
}
function isUnsafe(value, context) {
  assertString(value);
  assertContext(context);
  if (context instanceof RegExp) {
    return context.test(value);
  }
  if (typeof context === "string") {
    return matchContext(value, context) !== null;
  }
  for (const c of context) {
    if (matchContext(value, c) !== null) return true;
  }
  return false;
}

// ../../node_modules/fast-xml-parser/src/xmlparser/OrderedObjParser.js
function extractRawAttributes(prefixedAttrs, options) {
  if (!prefixedAttrs) return {};
  const attrs = options.attributesGroupName ? prefixedAttrs[options.attributesGroupName] : prefixedAttrs;
  if (!attrs) return {};
  const rawAttrs = {};
  for (const key in attrs) {
    if (key.startsWith(options.attributeNamePrefix)) {
      const rawName = key.substring(options.attributeNamePrefix.length);
      rawAttrs[rawName] = attrs[key];
    } else {
      rawAttrs[key] = attrs[key];
    }
  }
  return rawAttrs;
}
function extractNamespace(rawTagName) {
  if (!rawTagName || typeof rawTagName !== "string") return void 0;
  const colonIndex = rawTagName.indexOf(":");
  if (colonIndex !== -1 && colonIndex > 0) {
    const ns = rawTagName.substring(0, colonIndex);
    if (ns !== "xmlns") {
      return ns;
    }
  }
  return void 0;
}
var OrderedObjParser = class {
  constructor(options, externalEntities) {
    this.options = options;
    this.currentNode = null;
    this.tagsNodeStack = [];
    this.parseXml = parseXml;
    this.parseTextData = parseTextData;
    this.resolveNameSpace = resolveNameSpace;
    this.buildAttributesMap = buildAttributesMap;
    this.isItStopNode = isItStopNode;
    this.replaceEntitiesValue = replaceEntitiesValue;
    this.readStopNodeData = readStopNodeData;
    this.saveTextToParentTag = saveTextToParentTag;
    this.addChild = addChild;
    this.ignoreAttributesFn = getIgnoreAttributesFn(this.options.ignoreAttributes);
    this.entityExpansionCount = 0;
    this.currentExpandedLength = 0;
    let namedEntities = { ...XML };
    if (this.options.entityDecoder) {
      this.entityDecoder = this.options.entityDecoder;
    } else {
      if (typeof this.options.htmlEntities === "object") namedEntities = this.options.htmlEntities;
      else if (this.options.htmlEntities === true) namedEntities = { ...COMMON_HTML, ...CURRENCY };
      this.entityDecoder = new EntityDecoder2({
        namedEntities: { ...namedEntities, ...externalEntities },
        numericAllowed: this.options.htmlEntities,
        limit: {
          maxTotalExpansions: this.options.processEntities.maxTotalExpansions,
          maxExpandedLength: this.options.processEntities.maxExpandedLength,
          applyLimitsTo: this.options.processEntities.appliesTo
        },
        // onExternalEntity: (name, value) => isUnsafe(value) ? 'block' : 'allow',
        onInputEntity: (name, value) => (
          //TODO: VALID_CONTEXTS.HTML should be set only if this.options.htmlEntities
          isUnsafe(value, [VALID_CONTEXTS.HTML, VALID_CONTEXTS.XML]) ? ENTITY_ACTION.BLOCK : ENTITY_ACTION.ALLOW
        )
        //postCheck: resolved => resolved
      });
    }
    this.matcher = new Matcher();
    this.readonlyMatcher = this.matcher.readOnly();
    this.isCurrentNodeStopNode = false;
    this.stopNodeExpressionsSet = new ExpressionSet();
    const stopNodesOpts = this.options.stopNodes;
    if (stopNodesOpts && stopNodesOpts.length > 0) {
      for (let i = 0; i < stopNodesOpts.length; i++) {
        const stopNodeExp = stopNodesOpts[i];
        if (typeof stopNodeExp === "string") {
          this.stopNodeExpressionsSet.add(new Expression(stopNodeExp));
        } else if (stopNodeExp instanceof Expression) {
          this.stopNodeExpressionsSet.add(stopNodeExp);
        }
      }
      this.stopNodeExpressionsSet.seal();
    }
  }
};
function parseTextData(val, tagName, jPath, dontTrim, hasAttributes, isLeafNode, escapeEntities) {
  const options = this.options;
  if (val !== void 0) {
    if (options.trimValues && !dontTrim) {
      val = val.trim();
    }
    if (val.length > 0) {
      if (!escapeEntities) val = this.replaceEntitiesValue(val, tagName, jPath);
      const jPathOrMatcher = options.jPath ? jPath.toString() : jPath;
      const newval = options.tagValueProcessor(tagName, val, jPathOrMatcher, hasAttributes, isLeafNode);
      if (newval === null || newval === void 0) {
        return val;
      } else if (typeof newval !== typeof val || newval !== val) {
        return newval;
      } else if (options.trimValues) {
        return parseValue(val, options.parseTagValue, options.numberParseOptions);
      } else {
        const trimmedVal = val.trim();
        if (trimmedVal === val) {
          return parseValue(val, options.parseTagValue, options.numberParseOptions);
        } else {
          return val;
        }
      }
    }
  }
}
function resolveNameSpace(tagname) {
  if (this.options.removeNSPrefix) {
    const tags = tagname.split(":");
    const prefix = tagname.charAt(0) === "/" ? "/" : "";
    if (tags[0] === "xmlns") {
      return "";
    }
    if (tags.length === 2) {
      tagname = prefix + tags[1];
    }
  }
  return tagname;
}
var attrsRegx = new RegExp(`([^\\s=]+)\\s*(=\\s*(['"])([\\s\\S]*?)\\3)?`, "gm");
function buildAttributesMap(attrStr, jPath, tagName, force = false) {
  const options = this.options;
  if (force === true || options.ignoreAttributes !== true && typeof attrStr === "string") {
    const matches = getAllMatches(attrStr, attrsRegx);
    const len = matches.length;
    const attrs = {};
    const processedVals = new Array(len);
    let hasRawAttrs = false;
    const rawAttrsForMatcher = {};
    for (let i = 0; i < len; i++) {
      const attrName = this.resolveNameSpace(matches[i][1]);
      const oldVal = matches[i][4];
      if (attrName.length && oldVal !== void 0) {
        let val = oldVal;
        if (options.trimValues) val = val.trim();
        val = this.replaceEntitiesValue(val, tagName, this.readonlyMatcher);
        processedVals[i] = val;
        rawAttrsForMatcher[attrName] = val;
        hasRawAttrs = true;
      }
    }
    if (hasRawAttrs && typeof jPath === "object" && jPath.updateCurrent) {
      jPath.updateCurrent(rawAttrsForMatcher);
    }
    const jPathStr = options.jPath ? jPath.toString() : this.readonlyMatcher;
    let hasAttrs = false;
    for (let i = 0; i < len; i++) {
      const attrName = this.resolveNameSpace(matches[i][1]);
      if (this.ignoreAttributesFn(attrName, jPathStr)) continue;
      let aName = options.attributeNamePrefix + attrName;
      if (attrName.length) {
        if (options.transformAttributeName) {
          aName = options.transformAttributeName(aName);
        }
        aName = sanitizeName(aName, options);
        if (matches[i][4] !== void 0) {
          const oldVal = processedVals[i];
          const newVal = options.attributeValueProcessor(attrName, oldVal, jPathStr);
          if (newVal === null || newVal === void 0) {
            attrs[aName] = oldVal;
          } else if (typeof newVal !== typeof oldVal || newVal !== oldVal) {
            attrs[aName] = newVal;
          } else {
            attrs[aName] = parseValue(oldVal, options.parseAttributeValue, options.numberParseOptions);
          }
          hasAttrs = true;
        } else if (options.allowBooleanAttributes) {
          attrs[aName] = true;
          hasAttrs = true;
        }
      }
    }
    if (!hasAttrs) return;
    if (options.attributesGroupName && !options.preserveOrder) {
      const attrCollection = {};
      attrCollection[options.attributesGroupName] = attrs;
      return attrCollection;
    }
    return attrs;
  }
}
var parseXml = function(xmlData) {
  xmlData = xmlData.replace(/\r\n?/g, "\n");
  const xmlObj = new XmlNode("!xml");
  let currentNode = xmlObj;
  let textData = "";
  this.matcher.reset();
  this.entityDecoder.reset();
  this.entityExpansionCount = 0;
  this.currentExpandedLength = 0;
  const options = this.options;
  const docTypeReader = new DocTypeReader(options.processEntities);
  const xmlLen = xmlData.length;
  for (let i = 0; i < xmlLen; i++) {
    const ch = xmlData[i];
    if (ch === "<") {
      const c1 = xmlData.charCodeAt(i + 1);
      if (c1 === 47) {
        const closeIndex = findClosingIndex(xmlData, ">", i, "Closing Tag is not closed.");
        let tagName = xmlData.substring(i + 2, closeIndex).trim();
        if (options.removeNSPrefix) {
          const colonIndex = tagName.indexOf(":");
          if (colonIndex !== -1) {
            tagName = tagName.substr(colonIndex + 1);
          }
        }
        tagName = transformTagName(options.transformTagName, tagName, "", options).tagName;
        if (currentNode) {
          textData = this.saveTextToParentTag(textData, currentNode, this.readonlyMatcher);
        }
        const lastTagName = this.matcher.getCurrentTag();
        if (tagName && options.unpairedTagsSet.has(tagName)) {
          throw new Error(`Unpaired tag can not be used as closing tag: </${tagName}>`);
        }
        if (lastTagName && options.unpairedTagsSet.has(lastTagName)) {
          this.matcher.pop();
          this.tagsNodeStack.pop();
        }
        this.matcher.pop();
        this.isCurrentNodeStopNode = false;
        currentNode = this.tagsNodeStack.pop();
        textData = "";
        i = closeIndex;
      } else if (c1 === 63) {
        let tagData = readTagExp(xmlData, i, false, "?>");
        if (!tagData) throw new Error("Pi Tag is not closed.");
        textData = this.saveTextToParentTag(textData, currentNode, this.readonlyMatcher);
        const attsMap = this.buildAttributesMap(tagData.tagExp, this.matcher, tagData.tagName, true);
        if (attsMap) {
          const ver = attsMap[this.options.attributeNamePrefix + "version"];
          this.entityDecoder.setXmlVersion(Number(ver) || 1);
          docTypeReader.setXmlVersion(Number(ver) || 1);
        }
        if (options.ignoreDeclaration && tagData.tagName === "?xml" || options.ignorePiTags) {
        } else {
          const childNode = new XmlNode(tagData.tagName);
          childNode.add(options.textNodeName, "");
          if (tagData.tagName !== tagData.tagExp && tagData.attrExpPresent && options.ignoreAttributes !== true) {
            childNode[":@"] = attsMap;
          }
          this.addChild(currentNode, childNode, this.readonlyMatcher, i);
        }
        i = tagData.closeIndex + 1;
      } else if (c1 === 33 && xmlData.charCodeAt(i + 2) === 45 && xmlData.charCodeAt(i + 3) === 45) {
        const endIndex = findClosingIndex(xmlData, "-->", i + 4, "Comment is not closed.");
        if (options.commentPropName) {
          const comment = xmlData.substring(i + 4, endIndex - 2);
          textData = this.saveTextToParentTag(textData, currentNode, this.readonlyMatcher);
          currentNode.add(options.commentPropName, [{ [options.textNodeName]: comment }]);
        }
        i = endIndex;
      } else if (c1 === 33 && xmlData.charCodeAt(i + 2) === 68) {
        const result2 = docTypeReader.readDocType(xmlData, i);
        this.entityDecoder.addInputEntities(result2.entities);
        i = result2.i;
      } else if (c1 === 33 && xmlData.charCodeAt(i + 2) === 91) {
        const closeIndex = findClosingIndex(xmlData, "]]>", i, "CDATA is not closed.") - 2;
        const tagExp = xmlData.substring(i + 9, closeIndex);
        textData = this.saveTextToParentTag(textData, currentNode, this.readonlyMatcher);
        let val = this.parseTextData(tagExp, currentNode.tagname, this.readonlyMatcher, true, false, true, true);
        if (val == void 0) val = "";
        if (options.cdataPropName) {
          currentNode.add(options.cdataPropName, [{ [options.textNodeName]: tagExp }]);
        } else {
          currentNode.add(options.textNodeName, val);
        }
        i = closeIndex + 2;
      } else {
        let result2 = readTagExp(xmlData, i, options.removeNSPrefix);
        if (!result2) {
          const context = xmlData.substring(Math.max(0, i - 50), Math.min(xmlLen, i + 50));
          throw new Error(`readTagExp returned undefined at position ${i}. Context: "${context}"`);
        }
        let tagName = result2.tagName;
        const rawTagName = result2.rawTagName;
        let tagExp = result2.tagExp;
        let attrExpPresent = result2.attrExpPresent;
        let closeIndex = result2.closeIndex;
        ({ tagName, tagExp } = transformTagName(options.transformTagName, tagName, tagExp, options));
        if (options.strictReservedNames && (tagName === options.commentPropName || tagName === options.cdataPropName || tagName === options.textNodeName || tagName === options.attributesGroupName)) {
          throw new Error(`Invalid tag name: ${tagName}`);
        }
        if (currentNode && textData) {
          if (currentNode.tagname !== "!xml") {
            textData = this.saveTextToParentTag(textData, currentNode, this.readonlyMatcher, false);
          }
        }
        const lastTag = currentNode;
        if (lastTag && options.unpairedTagsSet.has(lastTag.tagname)) {
          currentNode = this.tagsNodeStack.pop();
          this.matcher.pop();
        }
        let isSelfClosing = false;
        if (tagExp.length > 0 && tagExp.lastIndexOf("/") === tagExp.length - 1) {
          isSelfClosing = true;
          if (tagName[tagName.length - 1] === "/") {
            tagName = tagName.substr(0, tagName.length - 1);
            tagExp = tagName;
          } else {
            tagExp = tagExp.substr(0, tagExp.length - 1);
          }
          attrExpPresent = tagName !== tagExp;
        }
        let prefixedAttrs = null;
        let rawAttrs = {};
        let namespace = void 0;
        namespace = extractNamespace(rawTagName);
        if (tagName !== xmlObj.tagname) {
          this.matcher.push(tagName, {}, namespace);
        }
        if (tagName !== tagExp && attrExpPresent) {
          prefixedAttrs = this.buildAttributesMap(tagExp, this.matcher, tagName);
          if (prefixedAttrs) {
            rawAttrs = extractRawAttributes(prefixedAttrs, options);
          }
        }
        if (tagName !== xmlObj.tagname) {
          this.isCurrentNodeStopNode = this.isItStopNode();
        }
        const startIndex = i;
        if (this.isCurrentNodeStopNode) {
          let tagContent = "";
          if (isSelfClosing) {
            i = result2.closeIndex;
          } else if (options.unpairedTagsSet.has(tagName)) {
            i = result2.closeIndex;
          } else {
            const result3 = this.readStopNodeData(xmlData, rawTagName, closeIndex + 1);
            if (!result3) throw new Error(`Unexpected end of ${rawTagName}`);
            i = result3.i;
            tagContent = result3.tagContent;
          }
          const childNode = new XmlNode(tagName);
          if (prefixedAttrs) {
            childNode[":@"] = prefixedAttrs;
          }
          childNode.add(options.textNodeName, tagContent);
          this.matcher.pop();
          this.isCurrentNodeStopNode = false;
          this.addChild(currentNode, childNode, this.readonlyMatcher, startIndex);
        } else {
          if (isSelfClosing) {
            ({ tagName, tagExp } = transformTagName(options.transformTagName, tagName, tagExp, options));
            const childNode = new XmlNode(tagName);
            if (prefixedAttrs) {
              childNode[":@"] = prefixedAttrs;
            }
            this.addChild(currentNode, childNode, this.readonlyMatcher, startIndex);
            this.matcher.pop();
            this.isCurrentNodeStopNode = false;
          } else if (options.unpairedTagsSet.has(tagName)) {
            const childNode = new XmlNode(tagName);
            if (prefixedAttrs) {
              childNode[":@"] = prefixedAttrs;
            }
            this.addChild(currentNode, childNode, this.readonlyMatcher, startIndex);
            this.matcher.pop();
            this.isCurrentNodeStopNode = false;
            i = result2.closeIndex;
            continue;
          } else {
            const childNode = new XmlNode(tagName);
            if (this.tagsNodeStack.length > options.maxNestedTags) {
              throw new Error("Maximum nested tags exceeded");
            }
            this.tagsNodeStack.push(currentNode);
            if (prefixedAttrs) {
              childNode[":@"] = prefixedAttrs;
            }
            this.addChild(currentNode, childNode, this.readonlyMatcher, startIndex);
            currentNode = childNode;
          }
          textData = "";
          i = closeIndex;
        }
      }
    } else {
      textData += xmlData[i];
    }
  }
  return xmlObj.child;
};
function addChild(currentNode, childNode, matcher, startIndex) {
  if (!this.options.captureMetaData) startIndex = void 0;
  const jPathOrMatcher = this.options.jPath ? matcher.toString() : matcher;
  const result2 = this.options.updateTag(childNode.tagname, jPathOrMatcher, childNode[":@"]);
  if (result2 === false) {
  } else if (typeof result2 === "string") {
    childNode.tagname = result2;
    currentNode.addChild(childNode, startIndex);
  } else {
    currentNode.addChild(childNode, startIndex);
  }
}
function replaceEntitiesValue(val, tagName, jPath) {
  const entityConfig = this.options.processEntities;
  if (!entityConfig || !entityConfig.enabled) {
    return val;
  }
  if (entityConfig.allowedTags) {
    const jPathOrMatcher = this.options.jPath ? jPath.toString() : jPath;
    const allowed = Array.isArray(entityConfig.allowedTags) ? entityConfig.allowedTags.includes(tagName) : entityConfig.allowedTags(tagName, jPathOrMatcher);
    if (!allowed) {
      return val;
    }
  }
  if (entityConfig.tagFilter) {
    const jPathOrMatcher = this.options.jPath ? jPath.toString() : jPath;
    if (!entityConfig.tagFilter(tagName, jPathOrMatcher)) {
      return val;
    }
  }
  return this.entityDecoder.decode(val);
}
function saveTextToParentTag(textData, parentNode, matcher, isLeafNode) {
  if (textData) {
    if (isLeafNode === void 0) isLeafNode = parentNode.child.length === 0;
    textData = this.parseTextData(
      textData,
      parentNode.tagname,
      matcher,
      false,
      parentNode[":@"] ? Object.keys(parentNode[":@"]).length !== 0 : false,
      isLeafNode
    );
    if (textData !== void 0 && textData !== "")
      parentNode.add(this.options.textNodeName, textData);
    textData = "";
  }
  return textData;
}
function isItStopNode() {
  if (this.stopNodeExpressionsSet.size === 0) return false;
  return this.matcher.matchesAny(this.stopNodeExpressionsSet);
}
function tagExpWithClosingIndex(xmlData, i, closingChar = ">") {
  let attrBoundary = 0;
  const len = xmlData.length;
  const closeCode0 = closingChar.charCodeAt(0);
  const closeCode1 = closingChar.length > 1 ? closingChar.charCodeAt(1) : -1;
  let result2 = "";
  let segmentStart = i;
  for (let index = i; index < len; index++) {
    const code = xmlData.charCodeAt(index);
    if (attrBoundary) {
      if (code === attrBoundary) attrBoundary = 0;
    } else if (code === 34 || code === 39) {
      attrBoundary = code;
    } else if (code === closeCode0) {
      if (closeCode1 !== -1) {
        if (xmlData.charCodeAt(index + 1) === closeCode1) {
          result2 += xmlData.substring(segmentStart, index);
          return { data: result2, index };
        }
      } else {
        result2 += xmlData.substring(segmentStart, index);
        return { data: result2, index };
      }
    } else if (code === 9 && !attrBoundary) {
      result2 += xmlData.substring(segmentStart, index) + " ";
      segmentStart = index + 1;
    }
  }
}
function findClosingIndex(xmlData, str, i, errMsg) {
  const closingIndex = xmlData.indexOf(str, i);
  if (closingIndex === -1) {
    throw new Error(errMsg);
  } else {
    return closingIndex + str.length - 1;
  }
}
function findClosingChar(xmlData, char, i, errMsg) {
  const closingIndex = xmlData.indexOf(char, i);
  if (closingIndex === -1) throw new Error(errMsg);
  return closingIndex;
}
function readTagExp(xmlData, i, removeNSPrefix, closingChar = ">") {
  const result2 = tagExpWithClosingIndex(xmlData, i + 1, closingChar);
  if (!result2) return;
  let tagExp = result2.data;
  const closeIndex = result2.index;
  const separatorIndex = tagExp.search(/\s/);
  let tagName = tagExp;
  let attrExpPresent = true;
  if (separatorIndex !== -1) {
    tagName = tagExp.substring(0, separatorIndex);
    tagExp = tagExp.substring(separatorIndex + 1).trimStart();
  }
  const rawTagName = tagName;
  if (removeNSPrefix) {
    const colonIndex = tagName.indexOf(":");
    if (colonIndex !== -1) {
      tagName = tagName.substr(colonIndex + 1);
      attrExpPresent = tagName !== result2.data.substr(colonIndex + 1);
    }
  }
  return {
    tagName,
    tagExp,
    closeIndex,
    attrExpPresent,
    rawTagName
  };
}
function readStopNodeData(xmlData, tagName, i) {
  const startIndex = i;
  let openTagCount = 1;
  const xmllen = xmlData.length;
  for (; i < xmllen; i++) {
    if (xmlData[i] === "<") {
      const c1 = xmlData.charCodeAt(i + 1);
      if (c1 === 47) {
        const closeIndex = findClosingChar(xmlData, ">", i, `${tagName} is not closed`);
        let closeTagName = xmlData.substring(i + 2, closeIndex).trim();
        if (closeTagName === tagName) {
          openTagCount--;
          if (openTagCount === 0) {
            return {
              tagContent: xmlData.substring(startIndex, i),
              i: closeIndex
            };
          }
        }
        i = closeIndex;
      } else if (c1 === 63) {
        const closeIndex = findClosingIndex(xmlData, "?>", i + 1, "StopNode is not closed.");
        i = closeIndex;
      } else if (c1 === 33 && xmlData.charCodeAt(i + 2) === 45 && xmlData.charCodeAt(i + 3) === 45) {
        const closeIndex = findClosingIndex(xmlData, "-->", i + 3, "StopNode is not closed.");
        i = closeIndex;
      } else if (c1 === 33 && xmlData.charCodeAt(i + 2) === 91) {
        const closeIndex = findClosingIndex(xmlData, "]]>", i, "StopNode is not closed.") - 2;
        i = closeIndex;
      } else {
        const tagData = readTagExp(xmlData, i, false);
        if (tagData) {
          const openTagName = tagData && tagData.tagName;
          if (openTagName === tagName && tagData.tagExp[tagData.tagExp.length - 1] !== "/") {
            openTagCount++;
          }
          i = tagData.closeIndex;
        }
      }
    }
  }
}
function parseValue(val, shouldParse, options) {
  if (shouldParse && typeof val === "string") {
    const newval = val.trim();
    if (newval === "true") return true;
    else if (newval === "false") return false;
    else return toNumber(val, options);
  } else {
    if (isExist(val)) {
      return val;
    } else {
      return "";
    }
  }
}
function transformTagName(fn, tagName, tagExp, options) {
  if (fn) {
    const newTagName = fn(tagName);
    if (tagExp === tagName) {
      tagExp = newTagName;
    }
    tagName = newTagName;
  }
  tagName = sanitizeName(tagName, options);
  return { tagName, tagExp };
}
function sanitizeName(name, options) {
  if (criticalProperties.includes(name)) {
    throw new Error(`[SECURITY] Invalid name: "${name}" is a reserved JavaScript keyword that could cause prototype pollution`);
  } else if (DANGEROUS_PROPERTY_NAMES.includes(name)) {
    return options.onDangerousProperty(name);
  }
  return name;
}

// ../../node_modules/fast-xml-parser/src/xmlparser/node2json.js
var METADATA_SYMBOL2 = XmlNode.getMetaDataSymbol();
function stripAttributePrefix(attrs, prefix) {
  if (!attrs || typeof attrs !== "object") return {};
  if (!prefix) return attrs;
  const rawAttrs = {};
  for (const key in attrs) {
    if (key.startsWith(prefix)) {
      const rawName = key.substring(prefix.length);
      rawAttrs[rawName] = attrs[key];
    } else {
      rawAttrs[key] = attrs[key];
    }
  }
  return rawAttrs;
}
function prettify(node, options, matcher, readonlyMatcher) {
  return compress(node, options, matcher, readonlyMatcher);
}
function compress(arr, options, matcher, readonlyMatcher) {
  let text;
  const compressedObj = {};
  for (let i = 0; i < arr.length; i++) {
    const tagObj = arr[i];
    const property = propName(tagObj);
    if (property !== void 0 && property !== options.textNodeName) {
      const rawAttrs = stripAttributePrefix(
        tagObj[":@"] || {},
        options.attributeNamePrefix
      );
      matcher.push(property, rawAttrs);
    }
    if (property === options.textNodeName) {
      if (text === void 0) text = tagObj[property];
      else text += "" + tagObj[property];
    } else if (property === void 0) {
      continue;
    } else if (tagObj[property]) {
      let val = compress(tagObj[property], options, matcher, readonlyMatcher);
      const isLeaf = isLeafTag(val, options);
      if (Object.keys(val).length === 0 && options.alwaysCreateTextNode) {
        val[options.textNodeName] = "";
      }
      if (tagObj[":@"]) {
        assignAttributes(val, tagObj[":@"], readonlyMatcher, options);
      } else if (Object.keys(val).length === 1 && val[options.textNodeName] !== void 0 && !options.alwaysCreateTextNode) {
        val = val[options.textNodeName];
      } else if (Object.keys(val).length === 0) {
        if (options.alwaysCreateTextNode) val[options.textNodeName] = "";
        else val = "";
      }
      if (tagObj[METADATA_SYMBOL2] !== void 0 && typeof val === "object" && val !== null) {
        val[METADATA_SYMBOL2] = tagObj[METADATA_SYMBOL2];
      }
      if (compressedObj[property] !== void 0 && Object.prototype.hasOwnProperty.call(compressedObj, property)) {
        if (!Array.isArray(compressedObj[property])) {
          compressedObj[property] = [compressedObj[property]];
        }
        compressedObj[property].push(val);
      } else {
        const jPathOrMatcher = options.jPath ? readonlyMatcher.toString() : readonlyMatcher;
        if (options.isArray(property, jPathOrMatcher, isLeaf)) {
          compressedObj[property] = [val];
        } else {
          compressedObj[property] = val;
        }
      }
      if (property !== void 0 && property !== options.textNodeName) {
        matcher.pop();
      }
    }
  }
  if (typeof text === "string") {
    if (text.length > 0) compressedObj[options.textNodeName] = text;
  } else if (text !== void 0) compressedObj[options.textNodeName] = text;
  return compressedObj;
}
function propName(obj) {
  const keys = Object.keys(obj);
  for (let i = 0; i < keys.length; i++) {
    const key = keys[i];
    if (key !== ":@") return key;
  }
}
function assignAttributes(obj, attrMap, readonlyMatcher, options) {
  if (attrMap) {
    const keys = Object.keys(attrMap);
    const len = keys.length;
    for (let i = 0; i < len; i++) {
      const atrrName = keys[i];
      const rawAttrName = atrrName.startsWith(options.attributeNamePrefix) ? atrrName.substring(options.attributeNamePrefix.length) : atrrName;
      const jPathOrMatcher = options.jPath ? readonlyMatcher.toString() + "." + rawAttrName : readonlyMatcher;
      if (options.isArray(atrrName, jPathOrMatcher, true, true)) {
        obj[atrrName] = [attrMap[atrrName]];
      } else {
        obj[atrrName] = attrMap[atrrName];
      }
    }
  }
}
function isLeafTag(obj, options) {
  const { textNodeName } = options;
  const propCount = Object.keys(obj).length;
  if (propCount === 0) {
    return true;
  }
  if (propCount === 1 && (obj[textNodeName] || typeof obj[textNodeName] === "boolean" || obj[textNodeName] === 0)) {
    return true;
  }
  return false;
}

// ../../node_modules/fast-xml-parser/src/xmlparser/XMLParser.js
var XMLParser = class {
  constructor(options) {
    this.externalEntities = {};
    this.options = buildOptions(options);
  }
  /**
   * Parse XML dats to JS object 
   * @param {string|Uint8Array} xmlData 
   * @param {boolean|Object} validationOption 
   */
  parse(xmlData, validationOption) {
    if (typeof xmlData !== "string" && xmlData.toString) {
      xmlData = xmlData.toString();
    } else if (typeof xmlData !== "string") {
      throw new Error("XML data is accepted in String or Bytes[] form.");
    }
    if (validationOption) {
      if (validationOption === true) validationOption = {};
      const result2 = validate(xmlData, validationOption);
      if (result2 !== true) {
        throw Error(`${result2.err.msg}:${result2.err.line}:${result2.err.col}`);
      }
    }
    const orderedObjParser = new OrderedObjParser(this.options, this.externalEntities);
    const orderedResult = orderedObjParser.parseXml(xmlData);
    if (this.options.preserveOrder || orderedResult === void 0) return orderedResult;
    else return prettify(orderedResult, this.options, orderedObjParser.matcher, orderedObjParser.readonlyMatcher);
  }
  /**
   * Add Entity which is not by default supported by this library
   * @param {string} key 
   * @param {string} value 
   */
  addEntity(key, value) {
    if (value.indexOf("&") !== -1) {
      throw new Error("Entity value can't have '&'");
    } else if (key.indexOf("&") !== -1 || key.indexOf(";") !== -1) {
      throw new Error("An entity must be set without '&' and ';'. Eg. use '#xD' for '&#xD;'");
    } else if (value === "&") {
      throw new Error("An entity with value '&' is not permitted");
    } else {
      this.externalEntities[key] = value;
    }
  }
  /**
   * Returns a Symbol that can be used to access the metadata
   * property on a node.
   * 
   * If Symbol is not available in the environment, an ordinary property is used
   * and the name of the property is here returned.
   * 
   * The XMLMetaData property is only present when `captureMetaData`
   * is true in the options.
   */
  static getMetaDataSymbol() {
    return XmlNode.getMetaDataSymbol();
  }
};

// ../../node_modules/fast-xml-parser/src/fxp.js
var XMLValidator = {
  validate
};

// ../../apps/web/lib/key-social-hub/geo-crawlability.ts
var AI_SEARCH_CRAWLER_AGENTS = [
  "oai-searchbot",
  "chatgpt-user",
  "claude-searchbot",
  "claude-user",
  "claude-web",
  "perplexitybot",
  "perplexity-user",
  "baiduspider",
  "bytespider",
  "petalbot",
  "youbot"
];
var AI_TRAINING_CRAWLER_AGENTS = [
  "gptbot",
  "claudebot",
  "anthropic-ai",
  "google-extended",
  "applebot-extended",
  "ccbot",
  "meta-externalagent",
  "amazonbot"
];
var AI_CRAWLER_AGENTS = [...AI_SEARCH_CRAWLER_AGENTS, ...AI_TRAINING_CRAWLER_AGENTS];
var CLIENT_REDIRECT_MARKERS = [
  // Next.js App Router：redirect() 抛在流式渲染开始之后，跳转降级成 RSC 负载里的摘要
  "NEXT_REDIRECT",
  "location.replace",
  "location.href",
  "location.assign",
  "window.location="
];
var SITEMAP_LOC_RE = /<loc>([^<]{1,2000})<\/loc>/gi;
function sameUrl(a, b) {
  const norm = (raw) => {
    try {
      const u = new URL(raw);
      const path4 = u.pathname.length > 1 && u.pathname.endsWith("/") ? u.pathname.slice(0, -1) : u.pathname;
      return `${u.host.toLowerCase()}${path4 === "/" ? "" : path4}${u.search}`;
    } catch {
      return raw.trim().replace(/\/$/, "");
    }
  };
  return norm(a) === norm(b);
}
function sitemapUrls(xml) {
  const out = [];
  SITEMAP_LOC_RE.lastIndex = 0;
  let hit = SITEMAP_LOC_RE.exec(xml);
  while (hit !== null) {
    out.push(hit[1].trim());
    hit = SITEMAP_LOC_RE.exec(xml);
  }
  return out;
}
function usableUrlSitemap(xml) {
  if (!xml || Buffer.byteLength(xml, "utf8") > MAX_SCAN_HTML_BYTES || isSourceAccessChallenge(xml)) return false;
  if (XMLValidator.validate(xml) !== true) return false;
  try {
    const parsed = new XMLParser({ ignoreAttributes: true, processEntities: false }).parse(xml);
    return parsed !== null && typeof parsed === "object" && Object.hasOwn(parsed, "urlset");
  } catch {
    return false;
  }
}
var TWO_LETTERS_RE = /^[a-z]{2}$/i;
function isLocaleSegment(segment) {
  const parts = segment.split("-");
  if (parts.length > 2) return false;
  if (!TWO_LETTERS_RE.test(parts[0])) return false;
  if (parts.length === 2 && (parts[1].length < 2 || parts[1].length > 4)) return false;
  return true;
}
function localePrefixes(urls) {
  const found = /* @__PURE__ */ new Set();
  for (const raw of urls) {
    let pathname;
    try {
      pathname = new URL(raw).pathname;
    } catch {
      continue;
    }
    const first = pathname.split("/").filter(Boolean)[0];
    if (first && isLocaleSegment(first)) found.add(first);
  }
  return [...found].sort();
}
function parseRobots(text) {
  const groups = [];
  let current = null;
  let lastLineWasAgent = false;
  for (const rawLine of text.split("\n")) {
    const hash = rawLine.indexOf("#");
    const line = (hash >= 0 ? rawLine.slice(0, hash) : rawLine).trim();
    if (!line) continue;
    const colon = line.indexOf(":");
    if (colon < 0) continue;
    const field = line.slice(0, colon).trim().toLowerCase();
    const value = line.slice(colon + 1).trim();
    if (field === "user-agent") {
      if (current === null || !lastLineWasAgent) {
        current = { agents: [], disallowAll: false, allowAll: false };
        groups.push(current);
      }
      current.agents.push(value.toLowerCase());
      lastLineWasAgent = true;
      continue;
    }
    if (field === "disallow" || field === "allow") {
      lastLineWasAgent = false;
      if (current === null) continue;
      if (value === "/") {
        if (field === "disallow") current.disallowAll = true;
        else current.allowAll = true;
      }
      continue;
    }
    lastLineWasAgent = false;
  }
  return groups;
}
function classifyBlockedAiCrawlers(robotsTxt) {
  const groups = parseRobots(robotsTxt);
  const wildcard = groups.find((g) => g.agents.includes("*")) ?? null;
  const isBlocked = (agent) => {
    const own = groups.find((g) => g.agents.includes(agent));
    const applicable = own ?? wildcard;
    return Boolean(applicable && applicable.disallowAll && !applicable.allowAll);
  };
  return {
    searchBlocked: AI_SEARCH_CRAWLER_AGENTS.filter(isBlocked),
    trainingBlocked: AI_TRAINING_CRAWLER_AGENTS.filter(isBlocked)
  };
}
function blockedAiCrawlers(robotsTxt) {
  const { searchBlocked, trainingBlocked } = classifyBlockedAiCrawlers(robotsTxt);
  return [...searchBlocked, ...trainingBlocked].filter(
    (agent) => AI_CRAWLER_AGENTS.includes(agent)
  );
}
var WHITESPACE_RUN_RE2 = /\s{1,200}/g;
function snippetAround(html, marker) {
  const at = html.indexOf(marker);
  if (at < 0) return marker;
  return html.slice(Math.max(0, at - 40), at + marker.length + 60).replace(WHITESPACE_RUN_RE2, " ").trim();
}
function runCrawlabilityChecks(input) {
  if (input.status < 200 || input.status >= 300 || Buffer.byteLength(input.html, "utf8") > MAX_SCAN_HTML_BYTES || isSourceAccessChallenge(input.html)) return [];
  const checks = [];
  const isThin = input.bodyTextLength < THIN_CONTENT_CHARS;
  const htmlDoc = input.htmlDoc ?? inspectHtmlDocument(input.html);
  checks.push({
    key: "thinHomepage",
    ok: !isThin,
    severity: "high",
    title: "\u9996\u9875\u6B63\u6587\u5BF9\u722C\u866B\u8FD1\u4E4E\u4E3A\u7A7A",
    detail: `\u6293\u53D6 ${input.finalUrl} \u540E\uFF0C\u53BB\u6389\u811A\u672C\u4E0E\u6807\u7B7E\u53EA\u5269 ${input.bodyTextLength} \u4E2A\u53EF\u89C1\u5B57\u7B26\uFF08\u5224\u5B9A\u9608\u503C ${THIN_CONTENT_CHARS}\uFF09\u3002\u8FD9\u4EC5\u4EE3\u8868\u672C\u6B21 HTTP \u6293\u53D6\uFF0C\u4E0D\u4EE3\u8868\u6240\u6709 AI \u5F15\u64CE\u7684\u5B9E\u9645\u8BBF\u95EE\u7ED3\u679C\u3002`,
    evidence: `HTTP ${input.status}\uFF0C\u6B63\u6587 ${input.bodyTextLength} \u5B57`,
    fix: "\u8BA9\u9996\u9875\u5728\u670D\u52A1\u7AEF\u5C31\u6E32\u67D3\u51FA\u6838\u5FC3\u4FE1\u606F\uFF08\u54C1\u724C\u5B9A\u4F4D\u3001\u4EA7\u54C1\u3001\u9002\u7528\u4EBA\u7FA4\uFF09\uFF0C\u4E0D\u8981\u4F9D\u8D56\u6D4F\u89C8\u5668\u6267\u884C JS \u4E4B\u540E\u624D\u586B\u5145\u3002"
  });
  const serverRedirected = !sameUrl(input.requestedUrl, input.finalUrl);
  const marker = CLIENT_REDIRECT_MARKERS.find((m) => input.html.includes(m)) ?? null;
  const metaRefresh = hasHtmlMetaRefresh(htmlDoc);
  const softRedirect = isThin && !serverRedirected && (marker !== null || metaRefresh);
  checks.push({
    key: "clientSideRedirect",
    ok: !softRedirect,
    severity: "high",
    title: "\u8DF3\u8F6C\u53EA\u5728\u6D4F\u89C8\u5668\u91CC\u751F\u6548\uFF0C\u722C\u866B\u8DDF\u4E0D\u8FC7\u53BB",
    detail: `\u670D\u52A1\u5668\u5BF9 ${input.requestedUrl} \u8FD4\u56DE HTTP ${input.status} \u4E14\u54CD\u5E94\u5934\u91CC\u6CA1\u6709 location\uFF0C\u8DF3\u8F6C\u6307\u4EE4\u5199\u5728\u9875\u9762\u5185\u90E8\uFF0C\u672C\u6B21\u4E0D\u6267\u884C JS \u7684\u6293\u53D6\u672A\u53D6\u5F97\u8DF3\u8F6C\u540E\u7684\u6B63\u6587\u3002\u662F\u5426\u5F71\u54CD\u5177\u4F53 AI \u5F15\u64CE\u4ECD\u9700\u6309\u5176\u5B9E\u9645\u8BBF\u95EE\u884C\u4E3A\u6838\u5B9E\u3002`,
    evidence: marker ? snippetAround(input.html, marker) : metaRefresh ? '<meta http-equiv="refresh">' : `HTTP ${input.status}\uFF0C\u65E0 location \u54CD\u5E94\u5934`,
    fix: "\u628A\u8DF3\u8F6C\u6539\u6210\u670D\u52A1\u7AEF\u7684 HTTP 308/301\uFF08Next.js \u7528 next.config \u7684 redirects() \u6216 middleware\uFF0C\u800C\u4E0D\u662F\u5728\u9875\u9762\u7EC4\u4EF6\u91CC redirect()\uFF09\uFF1B\u6216\u8005\u5E72\u8106\u8BA9\u8FD9\u4E2A URL \u76F4\u63A5\u8FD4\u56DE\u5185\u5BB9\u3002"
  });
  const canonical = getHtmlCanonicalUrl(htmlDoc);
  const selfCanonicalEmpty = canonical !== null && isThin && sameUrl(canonical, input.finalUrl);
  checks.push({
    key: "canonicalToEmptyPage",
    ok: !selfCanonicalEmpty,
    severity: "high",
    title: "canonical \u6307\u5411\u7684\u6B63\u662F\u8FD9\u5F20\u7A7A\u9875\u9762",
    detail: "\u8FD9\u4E2A URL \u81EA\u79F0\u662F\u5185\u5BB9\u7684\u6743\u5A01\u7248\u672C\uFF0C\u672C\u8EAB\u5374\u6CA1\u6709\u6B63\u6587\u3002\u88F8\u57DF\u540D\u901A\u5E38\u662F\u522B\u4EBA\u505A\u5916\u94FE\u548C\u5206\u4EAB\u65F6\u5B9E\u9645\u4F1A\u5199\u7684\u5730\u5740\uFF0C\u6743\u91CD\u4F1A\u5361\u5728\u8FD9\u91CC\u4F20\u4E0D\u5230\u771F\u6B63\u6709\u5185\u5BB9\u7684\u9875\u9762\uFF0C\u641C\u7D22\u5F15\u64CE\u4E5F\u5BB9\u6613\u5224\u6210 soft 404\u3002",
    evidence: canonical ? `<link rel="canonical" href="${canonical}">\uFF0C\u540C\u9875\u6B63\u6587 ${input.bodyTextLength} \u5B57` : "",
    fix: "\u8BA9\u8FD9\u4E2A URL \u8981\u4E48\u771F\u7684\u6709\u5185\u5BB9\uFF0C\u8981\u4E48\u7528 HTTP \u8DF3\u8F6C\u628A\u7528\u6237\u548C\u722C\u866B\u90FD\u9001\u5230\u6709\u5185\u5BB9\u7684\u9875\u9762\uFF0C\u5E76\u628A canonical \u6307\u8FC7\u53BB\u3002"
  });
  if (usableUrlSitemap(input.sitemapXml)) {
    const urls = sitemapUrls(input.sitemapXml);
    const locales = localePrefixes(urls);
    const hasHreflang = input.html.toLowerCase().includes("hreflang");
    const multiLingualWithoutHreflang = locales.length >= 2 && !hasHreflang;
    checks.push({
      key: "missingHreflang",
      ok: !multiLingualWithoutHreflang,
      severity: "medium",
      title: "\u591A\u8BED\u8A00\u7AD9\u6CA1\u6709\u58F0\u660E hreflang",
      detail: `sitemap \u663E\u793A\u7AD9\u70B9\u6709 ${locales.length} \u4E2A\u8BED\u8A00\u5206\u652F\uFF0C\u4F46\u9875\u9762\u91CC\u6CA1\u6709\u4EFB\u4F55 hreflang \u58F0\u660E\u3002\u5404\u8BED\u8A00\u7248\u672C\u4E92\u4E0D\u58F0\u660E\u662F\u5F7C\u6B64\u7684\u7FFB\u8BD1\uFF0C\u641C\u7D22\u5F15\u64CE\u4F1A\u5F53\u6210\u591A\u4EFDcompeting\u7684\u91CD\u590D\u5185\u5BB9\u5904\u7406\uFF0C\u800C\u4E0D\u662F\u540C\u4E00\u9875\u7684\u8BED\u8A00\u53D8\u4F53\u3002`,
      evidence: `\u8BED\u8A00\u5206\u652F\uFF1A${locales.join("\u3001")}\uFF1B\u9875\u9762 hreflang \u58F0\u660E\u6570\uFF1A0`,
      fix: "\u5728\u6BCF\u4E2A\u8BED\u8A00\u7248\u672C\u7684 <head> \u91CC\u4E92\u76F8\u58F0\u660E hreflang\uFF08\u542B x-default\uFF09\uFF0C\u6216\u7528 Next.js \u7684 alternates.languages \u751F\u6210\u3002"
    });
  }
  checks.push(...runAuxiliaryCrawlabilityChecks(input));
  return checks;
}
function runAuxiliaryCrawlabilityChecks(input) {
  const checks = [];
  if (usableUrlSitemap(input.sitemapXml)) {
    const urls = sitemapUrls(input.sitemapXml);
    const landingListed = urls.some((u) => sameUrl(u, input.finalUrl));
    checks.push({
      key: "sitemapMissingRoot",
      ok: landingListed,
      severity: "low",
      title: "sitemap \u6CA1\u6709\u6536\u5F55\u8FD9\u4E2A\u5165\u53E3\u9875",
      detail: `\u672C\u6B21\u8BFB\u53D6\u7684 URL \u6E05\u5355\u91CC\u6709 ${urls.length} \u6761 URL\uFF0C\u4F46\u6CA1\u6709 ${input.finalUrl}\uFF1B\u5C1A\u672A\u6838\u5BF9\u5176\u4ED6\u5B50\u6E05\u5355\uFF0C\u4E0D\u80FD\u636E\u6B64\u65AD\u8A00\u8BE5\u9875\u9762\u662F\u5B64\u513F\u9875\u3002`,
      evidence: `sitemap \u5171 ${urls.length} \u6761\uFF0C\u793A\u4F8B\uFF1A${urls.slice(0, 3).join("\u3001") || "\uFF08\u7A7A\uFF09"}`,
      fix: "\u5148\u6838\u5BF9\u5176\u4ED6\u7AD9\u70B9\u56FE\u662F\u5426\u5DF2\u5217\u5165\u8BE5\u5165\u53E3\u9875\uFF1B\u786E\u8BA4\u9057\u6F0F\u540E\uFF0C\u518D\u6309\u7F51\u7AD9\u7D22\u5F15\u7B56\u7565\u8865\u5145\u3002"
    });
  }
  if (input.robotsTxt !== null && !isSourceAccessChallenge(input.robotsTxt) && !input.robotsTxt.trimStart().startsWith("<") && parseRobots(input.robotsTxt).length > 0) {
    const { searchBlocked, trainingBlocked } = classifyBlockedAiCrawlers(input.robotsTxt);
    const hasSearchBlock = searchBlocked.length > 0;
    const allBlocked = blockedAiCrawlers(input.robotsTxt);
    checks.push({
      key: "aiCrawlerBlocked",
      ok: !hasSearchBlock,
      severity: "high",
      title: "robots.txt \u5C4F\u853D\u4E86 AI \u5F15\u64CE\u7684\u722C\u866B",
      detail: hasSearchBlock ? `robots.txt \u660E\u786E\u7981\u6B62\u4E86 ${searchBlocked.join("\u3001")} \u7B49 AI \u68C0\u7D22\u6216\u5B9E\u65F6\u8BBF\u95EE\u722C\u866B\u6293\u53D6\u5168\u7AD9${trainingBlocked.length ? `\uFF08\u540C\u65F6\u9650\u5236\u4E86 ${trainingBlocked.join("\u3001")} \u7B49\u8BAD\u7EC3\u91C7\u96C6\uFF09` : ""}\u3002\u5C4F\u853D\u68C0\u7D22\u4E0E\u5B9E\u65F6\u8BBF\u95EE\u722C\u866B\u4F1A\u76F4\u63A5\u5F71\u54CD AI \u641C\u7D22\u6536\u5F55\u4E0E\u5B9E\u65F6\u5F15\u7528\u3002` : trainingBlocked.length > 0 ? `\u672A\u53D1\u73B0 AI \u68C0\u7D22\u4E0E\u5B9E\u65F6\u8BBF\u95EE\u722C\u866B\u7684\u5168\u7AD9\u5C4F\u853D\u89C4\u5219\uFF1B\u5F53\u524D\u4EC5\u9650\u5236\u4E86 ${trainingBlocked.join("\u3001")} \u7B49\u7EAF\u6A21\u578B\u8BAD\u7EC3\u91C7\u96C6\uFF0C\u5C5E\u4E8E\u5E38\u89C1\u5F00\u653E\u7B56\u7565\u3002` : "\u672A\u53D1\u73B0\u5DF2\u68C0\u67E5 AI \u722C\u866B\u7684\u5168\u7AD9\u5C4F\u853D\u89C4\u5219\u3002",
      evidence: hasSearchBlock ? `\u88AB\u5C4F\u853D\u7684\u68C0\u7D22/\u8BBF\u95EE\u722C\u866B\uFF1A${searchBlocked.join("\u3001")}${trainingBlocked.length ? `\uFF1B\u53E6\u9650\u5236\u8BAD\u7EC3\u722C\u866B\uFF1A${trainingBlocked.join("\u3001")}` : ""}` : trainingBlocked.length > 0 ? `\u4EC5\u9650\u5236\u8BAD\u7EC3\u722C\u866B\uFF1A${trainingBlocked.join("\u3001")}` : allBlocked.length > 0 ? `\u88AB\u5C4F\u853D\uFF1A${allBlocked.join("\u3001")}` : "",
      fix: "\u5982\u679C\u5E0C\u671B\u88AB AI \u5F15\u64CE\u641C\u7D22\u548C\u5F15\u7528\uFF0C\u8BF7\u653E\u884C OAI-SearchBot\u3001ChatGPT-User\u3001PerplexityBot\u3001Baiduspider \u7B49\u68C0\u7D22\u4E0E\u5B9E\u65F6\u8BBF\u95EE\u722C\u866B\uFF1B\u7EAF\u6A21\u578B\u8BAD\u7EC3\u722C\u866B\uFF08\u5982 GPTBot\u3001Google-Extended\u3001CCBot\uFF09\u53EF\u6309\u81EA\u8EAB\u7248\u6743\u7B56\u7565\u51B3\u5B9A\u662F\u5426\u9650\u5236\u3002"
    });
  }
  return checks;
}

// ../../apps/web/lib/key-social-hub/geo/website-check/supplemental.ts
var BAIDU_VERIFY_CODE_RE = /^[a-zA-Z0-9_-]{4,64}$/;
var BAIDU_TITLE_MAX_DISPLAY_BYTES = 64;
var BAIDU_TITLE_SEVERE_DISPLAY_BYTES = 72;
var GLOBAL_TITLE_MAX_CHARS = 60;
function calculateTitleDisplayBytes(text) {
  let bytes = 0;
  for (const ch of text) {
    const code = ch.codePointAt(0) ?? 0;
    bytes += code <= 127 ? 1 : 2;
  }
  return bytes;
}
var SKIP_STATIC_ASSET_RE = /\.(?:png|jpe?g|gif|webp|svg|ico|css|js|mjs|map|woff2?|ttf|pdf|zip|tar|gz|mp4|mp3|xml|json|txt)$/i;
var CONTENT_PATH_RE = /\/(?:blog|news|articles?|posts?|guides?|geo-guide|docs?|wiki|knowledge|cases?|customers?|stories|resources?|faq|faqs|help|research|reports?|insights?|academy|learn|glossary|compare|vs|columns?|zhuanlan|wenzhang|anli|zixun|baike)(?:\/|$)/i;
var SITEMAP_INDEX_RE = /<sitemapindex\b/i;
var SITEMAP_LOC_RE2 = /<loc>\s{0,20}([^<\s]{1,300})\s{0,20}<\/loc>/gi;
var URL_BLOCK_RE = /<url>([\s\S]{1,4000}?)<\/url>/gi;
var LASTMOD_RE = /<lastmod>\s{0,20}(\d{4}-\d{2}-\d{2})/i;
var DATE_VALUE_RE = /^(?:19|20)\d{2}[-/.]\d{1,2}[-/.]\d{1,2}/;
var VERIFIABLE_EVIDENCE_RE = /(?:样本量|实测\s{0,6}\d{1,6}|抽样\s{0,6}\d{1,6}|测试了\s{0,6}\d{1,6}|客户案例|案例研究|真实案例|第三方测评|独立测评|数据来源|引用来源|出处|行业基准|对比测试|检测报告编号|白皮书|case study|benchmark|sample size)/gi;
function classifyTlsKeyType(input) {
  if (input.asn1Curve || input.nistCurve) return "ecdsa";
  if (input.modulus) return "rsa";
  const cipher = (input.cipherName ?? "").toUpperCase();
  if (cipher.includes("ECDSA")) return "ecdsa";
  if (cipher.includes("_RSA_") || cipher.startsWith("RSA")) return "rsa";
  if (typeof input.bits === "number" && input.bits >= 1024) return "rsa";
  if (typeof input.bits === "number" && input.bits > 0 && input.bits <= 521) return "ecdsa";
  return "unknown";
}
function summarizeSitemapContentMetrics(rawSitemap) {
  if (!rawSitemap) {
    return { isIndex: false, sitemapUrlCount: null, contentPageCount: null, contentPathSample: [] };
  }
  if (SITEMAP_INDEX_RE.test(rawSitemap.slice(0, 4e3))) {
    return { isIndex: true, sitemapUrlCount: null, contentPageCount: null, contentPathSample: [] };
  }
  if (!usableUrlSitemap(rawSitemap)) {
    return { isIndex: false, sitemapUrlCount: null, contentPageCount: null, contentPathSample: [] };
  }
  const slice = rawSitemap.slice(0, 2e5);
  const uniquePaths = /* @__PURE__ */ new Set();
  const contentPaths = /* @__PURE__ */ new Set();
  SITEMAP_LOC_RE2.lastIndex = 0;
  let match;
  let scanned = 0;
  while ((match = SITEMAP_LOC_RE2.exec(slice)) !== null && scanned < 500) {
    scanned += 1;
    try {
      const parsed = new URL(match[1].trim());
      if (SKIP_STATIC_ASSET_RE.test(parsed.pathname)) continue;
      const normPath = parsed.pathname.replace(/\/+$/, "") || "/";
      uniquePaths.add(normPath);
      if (CONTENT_PATH_RE.test(normPath)) contentPaths.add(normPath);
    } catch {
    }
  }
  return {
    isIndex: false,
    sitemapUrlCount: uniquePaths.size,
    contentPageCount: contentPaths.size,
    contentPathSample: [...contentPaths].slice(0, 3)
  };
}
function extractBaiduVerifyCodes(doc) {
  return getAllHtmlMetaContents(doc, "baidu-site-verification", 10);
}
function countVerifiableEvidenceSignals(bodyText) {
  const sample = bodyText.slice(0, 6e4);
  const matches = sample.match(VERIFIABLE_EVIDENCE_RE);
  if (!matches) return 0;
  return new Set(matches.map((item) => item.trim().toLowerCase())).size;
}
function ev(label, value, url) {
  const text = String(value ?? "").replace(/\s{1,100}/g, " ").trim();
  if (!text) return [];
  return [{ label, value: text.slice(0, 320), ...url ? { url } : {} }];
}
function extractMeaningfulTerms(text) {
  const cleaned = text.replace(/[｜|—–\-·•,，。！？!?：:()（）【】[\]/\\]/g, " ").toLowerCase();
  const terms = /* @__PURE__ */ new Set();
  for (const m of cleaned.matchAll(/[a-z0-9]{2,32}/g)) {
    const token = m[0];
    if (!["www", "com", "cn", "http", "https", "the", "and", "for"].includes(token)) {
      terms.add(token);
    }
  }
  for (const m of cleaned.matchAll(/[\u4e00-\u9fa5]{2,20}/g)) {
    const seg = m[0];
    terms.add(seg);
    if (seg.length >= 4) {
      for (let i = 0; i <= seg.length - 2 && i < 12; i += 2) {
        terms.add(seg.slice(i, i + 2));
      }
    }
  }
  return [...terms];
}
function splitMetaKeywords(raw) {
  return raw.split(/[,，、|｜;；]{1,10}/).map((s) => s.trim()).filter(Boolean);
}
function detectRepeatedTitlePhrase(title) {
  const lower = title.toLowerCase();
  const segments = lower.replace(/[｜|_—–\-·•,，。！？!?：:()（）【】[\]/\\]/g, " ").split(/\s{1,20}/).map((s) => s.trim()).filter((s) => s.length >= 2);
  const counts = /* @__PURE__ */ new Map();
  for (const tok of segments) {
    const next = (counts.get(tok) ?? 0) + 1;
    counts.set(tok, next);
    if (next >= 3) return tok;
  }
  const candidates = /* @__PURE__ */ new Set();
  for (const seg of segments) {
    if (seg.length >= 2 && seg.length <= 8) candidates.add(seg);
    for (const m of seg.matchAll(/[a-z0-9]{2,12}[\u4e00-\u9fa5]{1,4}|[\u4e00-\u9fa5]{2,4}/g)) {
      candidates.add(m[0]);
    }
  }
  for (const cand of candidates) {
    let idx = 0;
    let hits = 0;
    while ((idx = lower.indexOf(cand, idx)) !== -1) {
      hits += 1;
      idx += cand.length;
      if (hits >= 3) return cand;
    }
  }
  return null;
}
function extractHomepageSitemapLastmod(sitemapXml, homepageUrl) {
  if (!sitemapXml) return null;
  let normHome;
  try {
    const parsed = new URL(homepageUrl);
    normHome = `${parsed.origin}${parsed.pathname.replace(/\/+$/, "") || "/"}`;
  } catch {
    return null;
  }
  const slice = sitemapXml.slice(0, 2e5);
  URL_BLOCK_RE.lastIndex = 0;
  let match;
  let blocks = 0;
  while ((match = URL_BLOCK_RE.exec(slice)) !== null && blocks < 500) {
    blocks += 1;
    const block = match[1] ?? "";
    const locMatch = block.match(/<loc>\s{0,20}([^<\s]{1,300})\s{0,20}<\/loc>/i);
    const lastmodMatch = block.match(LASTMOD_RE);
    if (!locMatch?.[1] || !lastmodMatch?.[1]) continue;
    try {
      const parsedLoc = new URL(locMatch[1].trim());
      const normLoc = `${parsedLoc.origin}${parsedLoc.pathname.replace(/\/+$/, "") || "/"}`;
      if (normLoc === normHome) return lastmodMatch[1];
    } catch {
    }
  }
  return null;
}
var ANALYTICS_TOOL_SIGNATURES = [
  { label: "\u767E\u5EA6\u7EDF\u8BA1", srcNeedles: ["hm.baidu.com"], hintKeys: ["baidu_hm"] },
  { label: "Google Analytics / GTM", srcNeedles: ["googletagmanager.com", "google-analytics.com"], hintKeys: ["google_analytics", "gtm"] },
  { label: "CNZZ / \u53CB\u76DF", srcNeedles: ["cnzz.com", "umeng.com"], hintKeys: ["cnzz"] },
  { label: "51.la", srcNeedles: ["51.la"], hintKeys: ["51la"] },
  { label: "Microsoft Clarity", srcNeedles: ["clarity.ms"], hintKeys: ["clarity"] },
  { label: "Plausible", srcNeedles: ["plausible.io"], hintKeys: ["plausible"] },
  { label: "Umami", srcNeedles: ["umami"], hintKeys: ["umami"] },
  { label: "Matomo", srcNeedles: ["matomo", "piwik"], hintKeys: ["matomo"] },
  { label: "Cloudflare Web Analytics", srcNeedles: ["cloudflareinsights.com"], hintKeys: ["cloudflare_analytics"] },
  { label: "\u795E\u7B56\u6570\u636E", srcNeedles: ["sensorsdata"], hintKeys: ["sensors"] },
  { label: "GrowingIO", srcNeedles: ["growingio"], hintKeys: ["growingio"] },
  { label: "PostHog", srcNeedles: ["posthog"], hintKeys: ["posthog"] },
  { label: "Vercel Analytics", srcNeedles: ["/_vercel/insights", "va.vercel-scripts.com"], hintKeys: [] }
];
function detectAnalyticsTools(doc) {
  const lowerSrcs = doc.scriptSrcs.map((s) => s.toLowerCase());
  const hintSet = new Set(doc.inlineAnalyticsHints);
  const detected = [];
  for (const sig of ANALYTICS_TOOL_SIGNATURES) {
    const matchedSrc = sig.srcNeedles.some((needle) => lowerSrcs.some((src) => src.includes(needle)));
    const matchedHint = sig.hintKeys.some((key) => hintSet.has(key));
    if (matchedSrc || matchedHint) detected.push(sig.label);
  }
  return detected;
}
function evaluateTlsBaiduRsa(input, isChinese) {
  const base = {
    key: "tls_baidu_rsa",
    title: "\u767E\u5EA6 HTTPS \u8BC1\u4E66\u517C\u5BB9\u6027\uFF08RSA vs ECDSA\uFF09",
    category: "china_seo",
    impact: "\u56FD\u5185\u90E8\u5206\u722C\u866B\u4E0E\u767E\u5EA6\u641C\u7D22\u8D44\u6E90\u5E73\u53F0\u9A8C\u8BC1\u5668\u5BF9\u7EAF ECDSA\uFF08\u5982 Caddy/Let's Encrypt \u9ED8\u8BA4 P-256\uFF09\u5B58\u5728\u63E1\u624B\u517C\u5BB9\u98CE\u9669\uFF0C\u53EF\u80FD\u5BFC\u81F4\u9A8C\u8BC1\u6216\u6293\u53D6\u62A5\u8FDE\u63A5\u5931\u8D25\u3002",
    recommendation: "\u5728 Caddy \u5BF9\u5E94\u7AD9\u70B9\u5757\u8865\u5145 tls { key_type rsa2048 }\uFF08\u6216\u5728 Nginx/CDN \u914D\u7F6E RSA 2048 \u6216 RSA+ECDSA \u53CC\u8BC1\u4E66\uFF09\u540E\u91CD\u65B0\u7B7E\u53D1\u3002"
  };
  if (!input.isHttps) {
    return { ...base, status: "not_applicable", result: "\u6700\u7EC8\u5730\u5740\u672A\u4F7F\u7528 HTTPS\uFF0C\u8DF3\u8FC7\u767E\u5EA6 TLS \u8BC1\u4E66\u7B97\u6CD5\u68C0\u67E5", evidence: [] };
  }
  if (!isChinese) {
    return { ...base, status: "not_applicable", result: "\u975E\u4E2D\u6587\u7AD9\u70B9\uFF0C\u8DF3\u8FC7\u767E\u5EA6\u4E13\u7528 TLS \u8BC1\u4E66\u7B97\u6CD5\u68C0\u67E5", evidence: [] };
  }
  const cert = input.certificate;
  if (cert.status !== "valid" || !cert.keyType || cert.keyType === "unknown") {
    return {
      ...base,
      status: "unknown",
      result: cert.reason ? `\u672A\u53D6\u5F97\u8BC1\u4E66\u516C\u94A5\u7B97\u6CD5\uFF08${cert.reason}\uFF09` : "\u672C\u6B21\u672A\u53D6\u5F97\u8BC1\u4E66\u516C\u94A5\u7B97\u6CD5\u4FE1\u606F",
      evidence: ev("\u8BC1\u4E66\u72B6\u6001", cert.reason ?? cert.status)
    };
  }
  const certDesc = [cert.issuerCn, cert.curve ?? (cert.bits ? `${cert.keyType.toUpperCase()}-${cert.bits}` : cert.keyType.toUpperCase()), cert.cipherName].filter(Boolean).join(" / ");
  if (cert.keyType === "rsa") {
    return {
      ...base,
      status: "pass",
      result: `\u5DF2\u4F7F\u7528 RSA${cert.bits ? ` ${cert.bits}-bit` : ""} \u8BC1\u4E66\uFF0C\u517C\u5BB9\u767E\u5EA6/\u5934\u6761/\u641C\u72D7/Google/Bing \u5168\u5F15\u64CE\u63E1\u624B`,
      evidence: ev("\u8BC1\u4E66\u516C\u94A5", certDesc || "RSA")
    };
  }
  if (cert.rsaFallbackSupported === true) {
    return {
      ...base,
      status: "pass",
      result: `\u9ED8\u8BA4\u63E1\u624B\u4E3A ECDSA\uFF0C\u4F46\u5DF2\u8BC1\u5B9E\u652F\u6301 TLS 1.2 RSA \u53CC\u8BC1\u4E66\u56DE\u9000\uFF0C\u517C\u5BB9\u56FD\u5185\u641C\u7D22\u5F15\u64CE\u9A8C\u8BC1\u5668`,
      evidence: [...ev("\u9ED8\u8BA4\u8BC1\u4E66", certDesc || "ECDSA"), ...ev("RSA \u56DE\u9000", "\u652F\u6301 TLS 1.2 RSA \u53CC\u8BC1\u4E66")]
    };
  }
  if (cert.rsaFallbackSupported === false) {
    return {
      ...base,
      status: "issue",
      result: `\u68C0\u6D4B\u5230\u7EAF ECDSA \u8BC1\u4E66\u4E14\u4E0D\u652F\u6301 TLS 1.2 RSA \u56DE\u9000\uFF08${certDesc || "ECDSA"}\uFF09\uFF0C\u767E\u5EA6\u641C\u7D22\u8D44\u6E90\u5E73\u53F0\u9A8C\u8BC1\u5668\u4E0E\u90E8\u5206\u65E7\u7248\u56FD\u5185\u722C\u866B\u53EF\u80FD\u63E1\u624B\u5931\u8D25`,
      evidence: [...ev("\u8BC1\u4E66\u516C\u94A5", certDesc || "ECDSA"), ...ev("RSA \u56DE\u9000\u63A2\u6D4B", "TLS 1.2 RSA \u63E1\u624B\u672A\u901A\u8FC7")]
    };
  }
  return {
    ...base,
    status: "unknown",
    result: `\u9ED8\u8BA4\u63E1\u624B\u68C0\u6D4B\u5230 ECDSA \u8BC1\u4E66\uFF08${certDesc || "ECDSA"}\uFF09\uFF0C\u672C\u6B21\u672A\u5B8C\u6210 TLS 1.2 RSA \u53CC\u8BC1\u4E66\u56DE\u9000\u786E\u8BA4`,
    evidence: ev("\u8BC1\u4E66\u516C\u94A5", certDesc || "ECDSA")
  };
}
function evaluateBaiduVerifyConflict(input) {
  const base = {
    key: "baidu_verify_conflict",
    title: "\u7AD9\u957F\u5E73\u53F0\u9A8C\u8BC1\u8986\u76D6\u4E0E\u51B2\u7A81",
    category: "china_seo",
    impact: "\u91CD\u590D\u6302\u8F7D\u591A\u5957\u767E\u5EA6\u9A8C\u8BC1\u7801\u4E14\u65E7\u9A8C\u8BC1\u6587\u4EF6\u5931\u6548\uFF08404\uFF09\u65F6\uFF0C\u82E5\u7AD9\u957F\u5E73\u53F0\u4ECD\u7ED1\u5B9A\u65E7\u9A8C\u8BC1\u65B9\u5F0F\u4F1A\u5BFC\u81F4\u7AD9\u70B9\u9A8C\u8BC1\u5931\u6548\u3001\u4E3B\u52A8\u63A8\u9001\u4E0E\u6536\u5F55\u53D7\u963B\u3002",
    recommendation: "\u5728\u767E\u5EA6\u641C\u7D22\u8D44\u6E90\u5E73\u53F0\u6838\u5BF9\u5F53\u524D\u751F\u6548\u7684\u9A8C\u8BC1\u65B9\u5F0F\uFF0C\u6E05\u9664\u5931\u6548\u7684\u91CD\u590D\u9A8C\u8BC1\u7801\u4E0E 404 \u9A8C\u8BC1\u6587\u4EF6\uFF1B\u6309\u4E1A\u52A1\u9700\u8981\u8865\u5145\u5176\u4ED6\u641C\u7D22\u5F15\u64CE\u7AD9\u957F\u9A8C\u8BC1\u3002"
  };
  const doc = input.homeDoc;
  if (!doc) {
    return { ...base, status: "unknown", result: "\u7F3A\u5C11\u9996\u9875\u771F\u5B9E HTML\uFF0C\u672A\u68C0\u67E5\u7AD9\u957F\u5E73\u53F0\u9A8C\u8BC1\u6807\u7B7E", evidence: [] };
  }
  const platforms = [
    { label: "Google", metaName: "google-site-verification" },
    { label: "\u767E\u5EA6", metaName: "baidu-site-verification" },
    { label: "\u5934\u6761/\u8C46\u5305", metaName: "bytedance-verification-code" },
    { label: "\u641C\u72D7", metaName: "sogou_site_verification" },
    { label: "360", metaName: "360-site-verification" },
    { label: "Bing", metaName: "msvalidate.01" }
  ];
  const detected = [];
  const missing = [];
  for (const p of platforms) {
    if (getHtmlMetaContent(doc, p.metaName)) detected.push(p.label);
    else missing.push(p.label);
  }
  const hasToutiaoPush = doc.inlineAnalyticsHints.includes("toutiao_ttzz") || doc.scriptSrcs.some((src) => src.toLowerCase().includes("bytegoofy.com/goofy/ttzz/push.js"));
  const baiduCodes = extractBaiduVerifyCodes(doc);
  if (baiduCodes.length >= 2) {
    const files = input.baiduVerifyFiles ?? [];
    const okFiles = files.filter((f) => f.status !== null && f.status >= 200 && f.status < 300);
    const missingFiles = files.filter((f) => f.status === 404 || f.status === 410);
    if (okFiles.length > 0 && missingFiles.length > 0) {
      return {
        ...base,
        status: "issue",
        result: `\u9996\u9875\u540C\u65F6\u6302\u8F7D ${baiduCodes.length} \u5957\u767E\u5EA6\u9A8C\u8BC1\u7801\uFF0C\u5176\u4E2D ${missingFiles.length} \u4E2A\u9A8C\u8BC1\u6587\u4EF6\u8FD4\u56DE 404\u3001${okFiles.length} \u4E2A\u8FD4\u56DE 200\uFF0C\u5B58\u5728\u9A8C\u8BC1\u51B2\u7A81\u6216\u65E7\u9A8C\u8BC1\u5931\u6548\u98CE\u9669`,
        evidence: [
          ...ev("\u767E\u5EA6\u9A8C\u8BC1\u6807\u7B7E", baiduCodes.join("\u3001")),
          ...missingFiles.slice(0, 2).flatMap((f) => ev("\u5931\u6548\u9A8C\u8BC1\u6587\u4EF6", `HTTP ${f.status}`, f.url)),
          ...okFiles.slice(0, 1).flatMap((f) => ev("\u6709\u6548\u9A8C\u8BC1\u6587\u4EF6", `HTTP ${f.status}`, f.url))
        ].slice(0, 4)
      };
    }
    return {
      ...base,
      status: "info",
      result: `\u9996\u9875\u540C\u65F6\u5B58\u5728 ${baiduCodes.length} \u5957\u767E\u5EA6\u7AD9\u957F\u9A8C\u8BC1\u6807\u7B7E\uFF08${baiduCodes.join("\u3001")}\uFF09\uFF0C\u5EFA\u8BAE\u6838\u5BF9\u7AD9\u957F\u5E73\u53F0\u5F53\u524D\u751F\u6548\u7684\u4E00\u5957\u5E76\u6E05\u7406\u5197\u4F59\u6807\u7B7E`,
      evidence: [
        ...ev("\u767E\u5EA6\u9A8C\u8BC1\u6807\u7B7E", baiduCodes.join("\u3001")),
        ...ev("\u5DF2\u68C0\u6D4B\u7AD9\u957F\u5E73\u53F0", detected.join("\u3001") || "\u65E0")
      ]
    };
  }
  const coverageText = detected.length > 0 ? `\u9996\u9875\u5DF2\u68C0\u6D4B\u5230 HTML \u9A8C\u8BC1\u6807\u7B7E\uFF1A${detected.join("\u3001")}${hasToutiaoPush ? "\uFF08\u542B\u5934\u6761\u81EA\u52A8\u6536\u5F55\u811A\u672C\uFF09" : ""}\uFF08\u6CE8\uFF1ADNS TXT \u6216\u7EAF\u6587\u4EF6\u9A8C\u8BC1\u4E0D\u4F1A\u4F53\u73B0\u5728 HTML \u4E2D\uFF09` : "\u9996\u9875\u672A\u68C0\u6D4B\u5230\u5E38\u89C1\u7AD9\u957F\u5E73\u53F0 HTML \u9A8C\u8BC1\u6807\u7B7E\uFF08\u5982\u5DF2\u901A\u8FC7 DNS TXT \u6216\u6587\u4EF6\u9A8C\u8BC1\u53EF\u5FFD\u7565\uFF09";
  return {
    ...base,
    status: "info",
    result: coverageText,
    evidence: [
      ...ev("\u5DF2\u68C0\u6D4B\u6807\u7B7E", detected.join("\u3001") || "\u65E0"),
      ...ev("\u672A\u89C1 HTML \u6807\u7B7E", missing.join("\u3001") || "\u65E0")
    ]
  };
}
function evaluateContentLayerDepth(input) {
  const base = {
    key: "content_layer_depth",
    title: "\u5168\u7AD9\u5185\u5BB9\u8D44\u4EA7\u5C42\u539A\u5EA6",
    category: "content_asset",
    impact: "\u5168\u7AD9\u82E5\u53EA\u6709\u4E2A\u4F4D\u6570\u4EA7\u54C1/\u62A5\u4EF7/\u5173\u4E8E\u7B49\u8F6C\u5316\u9875\uFF0C\u7F3A\u5C11\u627F\u63A5\u884C\u4E1A\u95EE\u9898\u4E0E\u5B9E\u6D4B\u5BF9\u6BD4\u7684\u5185\u5BB9\u5C42\uFF0C\u641C\u7D22\u5F15\u64CE\u4E0E AI \u51E0\u4E4E\u6CA1\u6709\u53EF\u68C0\u7D22\u4E0E\u53EF\u5F15\u7528\u7684\u957F\u5C3E\u5165\u53E3\u3002",
    recommendation: "\u4E0A\u7EBF 10\u201315 \u7BC7\u4EE5\u4E0A\u9762\u5411\u771F\u5B9E\u63D0\u95EE\u7684\u95EE\u9898\u578B\u6307\u5357\u3001\u5BA2\u6237\u5B9E\u6D4B\u6848\u4F8B\u4E0E FAQ \u96C6\u7FA4\u9875\uFF0C\u5EFA\u7ACB\u4E3B\u9898\u67A2\u7EBD\u9875\u505A\u5185\u94FE\u805A\u5408\uFF0C\u5E76\u540C\u6B65\u7EB3\u5165 sitemap.xml\u3002"
  };
  const doc = input.homeDoc;
  if (!doc) {
    return { ...base, status: "unknown", result: "\u7F3A\u5C11\u9996\u9875\u771F\u5B9E HTML\uFF0C\u672A\u8BC4\u4F30\u5168\u7AD9\u5185\u5BB9\u8D44\u4EA7\u5C42", evidence: [] };
  }
  const homeContentPaths = /* @__PURE__ */ new Set();
  const baseUrl = input.finalUrl;
  if (baseUrl) {
    let baseHost = "";
    try {
      baseHost = new URL(baseUrl).hostname.toLowerCase().replace(/^www\./, "");
    } catch {
      baseHost = "";
    }
    for (const anchor of doc.anchors.slice(0, 400)) {
      if (!anchor.href) continue;
      try {
        const parsed = new URL(anchor.href, baseUrl);
        if (!["http:", "https:"].includes(parsed.protocol)) continue;
        const host = parsed.hostname.toLowerCase().replace(/^www\./, "");
        if (baseHost && host !== baseHost) continue;
        if (SKIP_STATIC_ASSET_RE.test(parsed.pathname)) continue;
        if (CONTENT_PATH_RE.test(parsed.pathname)) {
          homeContentPaths.add(parsed.pathname.replace(/\/+$/, "") || "/");
        }
      } catch {
      }
    }
  }
  const sampledContentPages = input.extraPages.filter((p) => ["article", "faq", "docs"].includes(p.kind)).length;
  const rawSitemap = input.sitemapHtml;
  const sitemapStats = summarizeSitemapContentMetrics(rawSitemap);
  if (sitemapStats.isIndex) {
    return {
      ...base,
      status: "unknown",
      result: "\u68C0\u6D4B\u5230\u591A\u6587\u4EF6\u7AD9\u70B9\u5730\u56FE\u7D22\u5F15\uFF08sitemapindex\uFF09\uFF0C\u672A\u5C55\u5F00\u5168\u7AD9\u5B50\u6E05\u5355\uFF0C\u4E0D\u5224\u4F5C\u5185\u5BB9\u5C42\u7F3A\u5931",
      evidence: ev("\u7AD9\u70B9\u5730\u56FE\u7C7B\u578B", "sitemapindex\uFF08\u591A\u6587\u4EF6\u7D22\u5F15\uFF09")
    };
  }
  if (sitemapStats.sitemapUrlCount !== null && sitemapStats.contentPageCount !== null) {
    const sitemapUrlCount = sitemapStats.sitemapUrlCount;
    const contentUrlCount = sitemapStats.contentPageCount;
    if (sitemapUrlCount > 0 && sitemapUrlCount <= 10 && contentUrlCount <= 1 && sampledContentPages <= 1) {
      return {
        ...base,
        status: "issue",
        result: `\u5168\u7AD9\u53EF\u7D22\u5F15\u9875\u9762\u4EC5 ${sitemapUrlCount} \u9875\uFF0C\u5176\u4E2D\u5185\u5BB9/\u6307\u5357/\u6848\u4F8B\u7C7B\u9875\u9762\u4EC5 ${contentUrlCount} \u9875\uFF0C\u51E0\u4E4E\u5168\u90E8\u4E3A\u4EA7\u54C1\u6216\u8F6C\u5316\u9875\uFF0C\u7F3A\u5C11\u627F\u63A5\u884C\u4E1A\u641C\u7D22\u7684\u5185\u5BB9\u8D44\u4EA7\u5C42`,
        evidence: [
          ...ev("sitemap \u9875\u9762\u603B\u6570", `${sitemapUrlCount} \u9875`),
          ...ev("\u5185\u5BB9\u578B\u8DEF\u5F84\u6570", `${contentUrlCount} \u9875\uFF08${sitemapStats.contentPathSample.join("\u3001") || "\u65E0"}\uFF09`),
          ...ev("\u9996\u9875\u5185\u5BB9\u680F\u76EE\u5165\u53E3", `${homeContentPaths.size} \u4E2A`)
        ]
      };
    }
    if (sitemapUrlCount <= 20 && contentUrlCount <= 2) {
      return {
        ...base,
        status: "info",
        result: `\u7AD9\u70B9\u5730\u56FE\u5171 ${sitemapUrlCount} \u9875\u3001\u5185\u5BB9\u578B\u9875\u9762 ${contentUrlCount} \u9875\uFF0C\u5185\u5BB9\u8D44\u4EA7\u5C42\u504F\u8584\uFF0C\u5EFA\u8BAE\u6301\u7EED\u8865\u5145\u95EE\u7B54\u578B\u6307\u5357\u4E0E\u6848\u4F8B\u9875`,
        evidence: [
          ...ev("sitemap \u9875\u9762\u603B\u6570", `${sitemapUrlCount} \u9875`),
          ...ev("\u5185\u5BB9\u578B\u8DEF\u5F84\u6570", `${contentUrlCount} \u9875`)
        ]
      };
    }
    return {
      ...base,
      status: "pass",
      result: `\u7AD9\u70B9\u5730\u56FE\u5171 ${sitemapUrlCount} \u4E2A\u9875\u9762\uFF0C\u542B ${contentUrlCount} \u4E2A\u5185\u5BB9/\u6307\u5357/\u6848\u4F8B\u7C7B\u9875\u9762\uFF0C\u5DF2\u5177\u5907\u5185\u5BB9\u5C42\u57FA\u7840`,
      evidence: [
        ...ev("sitemap \u9875\u9762\u603B\u6570", `${sitemapUrlCount} \u9875`),
        ...ev("\u5185\u5BB9\u578B\u8DEF\u5F84\u6570", `${contentUrlCount} \u9875`)
      ]
    };
  }
  if (homeContentPaths.size >= 3) {
    return {
      ...base,
      status: "pass",
      result: `\u672A\u8BFB\u5230\u5355\u5C42 sitemap\uFF0C\u4F46\u9996\u9875\u5185\u94FE\u5DF2\u53D1\u73B0 ${homeContentPaths.size} \u4E2A\u5185\u5BB9/\u6307\u5357/\u6848\u4F8B\u7C7B\u5165\u53E3`,
      evidence: ev("\u9996\u9875\u5185\u5BB9\u5165\u53E3", [...homeContentPaths].slice(0, 5).join("\u3001"))
    };
  }
  return {
    ...base,
    status: "info",
    result: `\u672A\u8BFB\u5230\u53EF\u7EDF\u8BA1\u7684\u5355\u5C42 sitemap\uFF0C\u4E14\u9996\u9875\u4EC5\u53D1\u73B0 ${homeContentPaths.size} \u4E2A\u5185\u5BB9/\u6848\u4F8B/FAQ \u5165\u53E3\uFF0C\u5EFA\u8BAE\u8865\u9F50 sitemap \u4E0E\u5185\u5BB9\u680F\u76EE`,
    evidence: ev("\u9996\u9875\u5185\u5BB9\u5165\u53E3", homeContentPaths.size ? [...homeContentPaths].join("\u3001") : "\u672A\u53D1\u73B0")
  };
}
function evaluateTdkChinaSeo(input, isChinese) {
  const base = {
    key: "tdk_china_seo",
    title: "\u8DE8\u5F15\u64CE TDK / H1 / \u5173\u952E\u8BCD\u4E0E\u79FB\u52A8\u9002\u914D",
    category: "china_seo",
    impact: "\u641C\u7D22\u5F15\u64CE\u5BF9 <title> \u957F\u5EA6\u65E0\u6536\u5F55\u6216\u6392\u540D\u786C\u9650\u5236\uFF0C\u4EC5\u6309\u50CF\u7D20/\u663E\u793A\u5BBD\u5EA6\u5728\u7ED3\u679C\u9875\u622A\u65AD\u6216\u6539\u5199\uFF08\u5168\u89D2\u6C49\u5B57\u5360 2 \u663E\u793A\u5B57\u8282\u3001\u82F1\u6587/\u6570\u5B57\u5360 1 \u663E\u793A\u5B57\u8282\uFF1B\u684C\u9762\u5355\u884C\u7EA6 64 \u5B57\u8282\u3001\u79FB\u52A8\u4E24\u884C\u7EA6 64\u201372 \u5B57\u8282\uFF09\uFF1B\u6807\u9898\u91CD\u590D\u5806\u8BCD\u3001keywords \u5806\u780C\u6216 Title \u4E0E H1 \u4E3B\u9898\u8131\u8282\u5219\u4F1A\u76F4\u63A5\u964D\u4F4E\u68C0\u7D22\u7406\u89E3\u5EA6\u3002",
    recommendation: '\u4E2D\u6587\u7AD9\u5EFA\u8BAE\u6309\u663E\u793A\u5BBD\u5EA6\u63A7\u5236 <title>\uFF08\u5B89\u5168\u57FA\u51C6 \u2264 64 \u663E\u793A\u5B57\u8282\uFF0C\u7EA6 32 \u4E2A\u7B49\u6548\u6C49\u5B57\uFF1B\u4E2D\u82F1\u6DF7\u5408 33\u201339 \u5B57\u7B26\u82E5\u672A\u8D85\u5BBD\u65E0\u9700\u786C\u5220\u5356\u70B9\uFF09\uFF0C\u5C06\u6838\u5FC3\u641C\u7D22\u8BCD\u4E0E\u5356\u70B9\u524D\u7F6E\uFF1B\u907F\u514D\u540C\u4E00\u8BCD\u91CD\u590D \u22653 \u6B21\uFF0Ckeywords \u63A7\u5236\u5728 5\u20138 \u8BCD\u4EE5\u5185\uFF0C\u5E76\u8865\u9F50 <meta name="applicable-device" content="pc,mobile">\u3002'
  };
  const doc = input.homeDoc;
  if (!doc) {
    return { ...base, status: "unknown", result: "\u7F3A\u5C11\u9996\u9875\u771F\u5B9E HTML\uFF0C\u672A\u68C0\u67E5 TDK \u4E0E\u79FB\u52A8\u9002\u914D\u89C4\u5219", evidence: [] };
  }
  const title = (doc.title ?? "").trim();
  const titleDisplayBytes = calculateTitleDisplayBytes(title);
  const h1 = (doc.headings.find((h) => h.level === 1)?.text ?? "").trim();
  const keywordsRaw = (getHtmlMetaContent(doc, "keywords") ?? "").trim();
  const keywordsList = keywordsRaw ? splitMetaKeywords(keywordsRaw) : [];
  const applicableDevice = (getHtmlMetaContent(doc, "applicable-device") ?? "").trim();
  const notes = [];
  const proofs = [];
  if (isChinese) {
    const eqCjk = (titleDisplayBytes / 2).toFixed(1);
    if (titleDisplayBytes > BAIDU_TITLE_SEVERE_DISPLAY_BYTES) {
      notes.push(
        `\u9996\u9875 <title> \u663E\u793A\u5BBD\u5EA6\u4E3A ${titleDisplayBytes} \u5B57\u8282\uFF08${title.length} \u5B57\u7B26\uFF0C\u7EA6 ${eqCjk} \u7B49\u6548\u6C49\u5B57\uFF0C\u8D85\u8FC7\u684C\u9762\u5355\u884C 64 \u4E0E\u79FB\u52A8\u4E24\u884C 72 \u663E\u793A\u5B57\u8282\uFF09\uFF0C\u767E\u5EA6\u4E0E Google \u5747\u6613\u622A\u65AD\u540E\u534A\u6BB5\u5356\u70B9\uFF08\u4E0D\u5F71\u54CD\u6536\u5F55\u4E0E\u6392\u540D\uFF0C\u4EC5\u5F71\u54CD\u70B9\u51FB\u7387\uFF09`
      );
      proofs.push(...ev("\u9996\u9875\u6807\u9898\u5BBD\u5EA6", `${titleDisplayBytes} \u663E\u793A\u5B57\u8282 / ${title.length} \u5B57\u7B26\uFF1A${title.slice(0, 60)}`));
    } else if (titleDisplayBytes > BAIDU_TITLE_MAX_DISPLAY_BYTES) {
      notes.push(
        `\u9996\u9875 <title> \u663E\u793A\u5BBD\u5EA6\u4E3A ${titleDisplayBytes} \u5B57\u8282\uFF08${title.length} \u5B57\u7B26\uFF0C\u7EA6 ${eqCjk} \u7B49\u6548\u6C49\u5B57\uFF0C\u7565\u8D85\u684C\u9762\u5355\u884C 64 \u663E\u793A\u5B57\u8282\uFF09\uFF0C\u684C\u9762\u7AEF\u53EF\u80FD\u88C1\u6389\u672B\u5C3E\u54C1\u724C\u540E\u7F00\uFF0C\u79FB\u52A8\u7AEF\u4E24\u884C\u901A\u5E38\u5B8C\u6574\uFF08\u4E0D\u5F71\u54CD\u6536\u5F55\u4E0E\u6392\u540D\uFF0C\u4E0D\u5FC5\u4E3A\u51D1\u5B57\u6570\u5220\u6838\u5FC3\u5356\u70B9\uFF09`
      );
      proofs.push(...ev("\u9996\u9875\u6807\u9898\u5BBD\u5EA6", `${titleDisplayBytes} \u663E\u793A\u5B57\u8282 / ${title.length} \u5B57\u7B26\uFF1A${title.slice(0, 60)}`));
    }
  } else if (title.length > GLOBAL_TITLE_MAX_CHARS) {
    notes.push(`\u9996\u9875 <title> \u957F\u5EA6\u4E3A ${title.length} \u5B57\u7B26\uFF08\u8D85\u8FC7\u5EFA\u8BAE\u663E\u793A\u4E0A\u9650 ${GLOBAL_TITLE_MAX_CHARS} \u5B57\u7B26\uFF0C\u684C\u9762\u641C\u7D22\u7ED3\u679C\u53EF\u80FD\u622A\u65AD\u5C3E\u90E8\uFF0C\u4E0D\u5F71\u54CD\u6536\u5F55\u4E0E\u6392\u540D\uFF09`);
    proofs.push(...ev("\u9996\u9875\u6807\u9898\u957F\u5EA6", `${title.length} \u5B57\u7B26\uFF1A${title.slice(0, 60)}`));
  }
  if (isChinese && input.extraPages.length > 0) {
    const overSubpages = input.extraPages.map((p) => {
      const subTitle = (p.doc.title ?? "").trim();
      return { url: p.url, len: subTitle.length, displayBytes: calculateTitleDisplayBytes(subTitle) };
    }).filter((p) => p.displayBytes > BAIDU_TITLE_MAX_DISPLAY_BYTES);
    if (overSubpages.length > 0) {
      const maxBytes = Math.max(...overSubpages.map((p) => p.displayBytes));
      const severeCount = overSubpages.filter((p) => p.displayBytes > BAIDU_TITLE_SEVERE_DISPLAY_BYTES).length;
      const scopeHint = severeCount > 0 ? `\u5176\u4E2D ${severeCount} \u9875\u8D85 72 \u5B57\u8282\u6613\u5728\u684C\u9762\u4E0E\u79FB\u52A8\u7AEF\u622A\u65AD\u540E\u534A\u6BB5\u5356\u70B9` : "\u4E3B\u8981\u5F71\u54CD\u684C\u9762\u5355\u884C\u672B\u5C3E\u54C1\u724C\u540E\u7F00\u5C55\u793A";
      notes.push(`\u62BD\u6837\u5185\u9875\u4E2D\u6709 ${overSubpages.length}/${input.extraPages.length} \u9875 <title> \u8D85\u8FC7 64 \u663E\u793A\u5B57\u8282\uFF08\u6700\u957F ${maxBytes} \u5B57\u8282\uFF0C${scopeHint}\uFF0C\u4E0D\u5F71\u54CD\u6536\u5F55\u4E0E\u6392\u540D\uFF09`);
      proofs.push(...ev("\u8D85\u5BBD\u5185\u9875\u62BD\u6837", overSubpages.slice(0, 2).map((p) => `${p.displayBytes}\u5B57\u8282/${p.len}\u5B57 ${p.url}`).join("\uFF1B")));
    }
  }
  const repeatedPhrase = title ? detectRepeatedTitlePhrase(title) : null;
  if (repeatedPhrase) {
    notes.push(`<title> \u4E2D\u201C${repeatedPhrase}\u201D\u91CD\u590D\u51FA\u73B0 \u22653 \u6B21\uFF0C\u5B58\u5728\u641C\u7D22\u7B97\u6CD5\u5224\u4F5C\u6807\u9898\u5806\u780C\u7684\u98CE\u9669`);
    proofs.push(...ev("\u6807\u9898\u91CD\u590D\u8BCD", repeatedPhrase));
  }
  if (keywordsList.length > 10 || keywordsRaw.length > 130) {
    notes.push(`meta keywords \u5171 ${keywordsList.length} \u4E2A\u8BCD\uFF08${keywordsRaw.length} \u5B57\u7B26\uFF09\uFF0C\u5B58\u5728\u5806\u780C\u4FE1\u53F7`);
    proofs.push(...ev("meta keywords", `${keywordsList.length} \u8BCD / ${keywordsRaw.length} \u5B57\u7B26`));
  }
  if (title && h1) {
    const titleTerms = extractMeaningfulTerms(title);
    const h1Lower = h1.toLowerCase();
    const matched = titleTerms.filter((term) => h1Lower.includes(term));
    if (titleTerms.length >= 2 && matched.length === 0) {
      notes.push(`\u9996\u9875 <title> \u4E0E <h1> \u7F3A\u5C11\u5171\u540C\u6838\u5FC3\u8BCD\uFF08H1\uFF1A\u201C${h1.slice(0, 32)}\u201D\uFF09`);
      proofs.push(...ev("H1 \u5BF9\u9F50", `H1\uFF1A${h1.slice(0, 50)}`));
    }
  }
  if (isChinese && !applicableDevice) {
    notes.push('\u4E2D\u6587\u9875\u672A\u58F0\u660E <meta name="applicable-device" content="pc,mobile">');
    proofs.push(...ev("\u79FB\u52A8\u9002\u914D\u58F0\u660E", "\u672A\u58F0\u660E applicable-device"));
  }
  if (notes.length > 0) {
    return {
      ...base,
      status: "info",
      result: notes.join("\uFF1B"),
      evidence: proofs.slice(0, 4)
    };
  }
  return {
    ...base,
    status: "pass",
    result: `\u9996\u9875\u6807\u9898\uFF08${titleDisplayBytes} \u663E\u793A\u5B57\u8282 / ${title.length} \u5B57\u7B26\uFF09\u3001H1 \u6838\u5FC3\u8BCD\u5BF9\u9F50\u3001meta keywords\uFF08${keywordsList.length} \u8BCD\uFF09${isChinese ? "\u4E0E\u767E\u5EA6\u79FB\u52A8\u9002\u914D\u58F0\u660E" : ""}\u5747\u7B26\u5408\u89C4\u8303`,
    evidence: ev("\u6807\u9898\u663E\u793A\u5BBD\u5EA6", `${titleDisplayBytes} \u663E\u793A\u5B57\u8282 / ${title.length} \u5B57\u7B26`)
  };
}
function evaluateBaiduDateUpdate(input, isChinese) {
  const base = {
    key: "baidu_date_update",
    title: "\u767E\u5EA6\u65F6\u95F4\u56E0\u5B50\uFF08dateUpdate\uFF09",
    category: "china_seo",
    impact: '\u767E\u5EA6\u641C\u7D22\u5F15\u64CE\u4F18\u5148\u8BFB\u53D6 <meta name="dateUpdate"> \u5224\u65AD\u7F51\u9875\u66F4\u65B0\u65F6\u6548\uFF1B\u4EC5\u5728\u9875\u9762\u6B63\u6587\u5199\u53EF\u89C1\u66F4\u65B0\u65E5\u671F\u65F6\uFF0C\u767E\u5EA6\u53EF\u80FD\u5FFD\u7565\u65F6\u6548\u52A0\u6743\u3002',
    recommendation: '\u5728\u4E2D\u6587\u9875\u9762 <head> \u6DFB\u52A0 <meta name="dateUpdate" content="YYYY-MM-DD">\uFF0C\u5E76\u4E0E JSON-LD dateModified\u3001sitemap <lastmod> \u4FDD\u6301\u540C\u6B65\u3002'
  };
  if (!input.homeDoc) {
    return { ...base, status: "unknown", result: "\u7F3A\u5C11\u9996\u9875\u771F\u5B9E HTML\uFF0C\u672A\u68C0\u67E5\u767E\u5EA6\u65F6\u95F4\u56E0\u5B50", evidence: [] };
  }
  if (!isChinese) {
    return { ...base, status: "not_applicable", result: "\u975E\u4E2D\u6587\u7AD9\u70B9\uFF0C\u8DF3\u8FC7\u767E\u5EA6\u65F6\u95F4\u56E0\u5B50\u68C0\u67E5", evidence: [] };
  }
  const dateUpdate = getHtmlMetaContent(input.homeDoc, "dateUpdate");
  if (!dateUpdate) {
    return {
      ...base,
      status: "info",
      result: '\u4E2D\u6587\u7AD9\u9996\u9875\u672A\u914D\u7F6E <meta name="dateUpdate"> \u767E\u5EA6\u65F6\u95F4\u56E0\u5B50',
      evidence: ev("meta[name=dateUpdate]", "\u672A\u58F0\u660E")
    };
  }
  if (!DATE_VALUE_RE.test(dateUpdate)) {
    return {
      ...base,
      status: "info",
      result: `\u5DF2\u58F0\u660E <meta name="dateUpdate">\uFF0C\u4F46\u683C\u5F0F\uFF08${dateUpdate}\uFF09\u4E0D\u89C4\u8303\uFF0C\u5EFA\u8BAE\u4F7F\u7528 YYYY-MM-DD`,
      evidence: ev("meta[name=dateUpdate]", dateUpdate)
    };
  }
  return {
    ...base,
    status: "pass",
    result: `\u5DF2\u914D\u7F6E\u767E\u5EA6\u65F6\u95F4\u56E0\u5B50 dateUpdate\uFF1A${dateUpdate}`,
    evidence: ev("meta[name=dateUpdate]", dateUpdate)
  };
}
function evaluateEntitySchemaCompleteness(input) {
  const base = {
    key: "entity_schema_completeness",
    title: "\u5B9E\u4F53 Schema \u4E0E\u4F5C\u8005\u7F72\u540D\u5B8C\u6574\u5EA6",
    category: "entity_and_measurement",
    impact: "Organization \u82E5\u7F3A\u5C11\u5916\u90E8\u5B98\u65B9\u4E3B\u4F53 sameAs\u3001\u529E\u516C\u5730\u5740\u3001\u8054\u7CFB\u7535\u8BDD\u6216\u6210\u7ACB\u65E5\u671F\uFF0C\u6216\u5185\u5BB9\u9875\u4F5C\u8005\u4EC5\u6807\u6CE8\u673A\u6784\u800C\u65E0\u4E2A\u4EBA/\u5BA1\u6838\u56E2\u961F\u7F72\u540D\uFF0CAI \u8F83\u96BE\u5B8C\u6210\u5B9E\u4F53\u5F52\u4E00\u4E0E\u53EF\u4FE1\u5EA6\u6838\u9A8C\u3002",
    recommendation: "\u4E3A Organization \u8865\u9F50\u771F\u5B9E address\u3001telephone\u3001foundingDate \u4E0E\u5916\u90E8\u5B98\u65B9\u4E3B\u9875 sameAs\uFF08\u6BCD\u516C\u53F8\u6216\u5144\u5F1F\u4EA7\u54C1\u5E94\u653E\u5728 parentOrganization\uFF0C\u4E0D\u8981\u6DF7\u5165 sameAs\uFF09\uFF1B\u6587\u7AE0/\u6307\u5357\u9875\u8865\u5145\u4E2A\u4EBA\u6216\u56E2\u961F\u7F72\u540D\u3002"
  };
  if (!input.homeDoc || !input.homeJsonLd) {
    return { ...base, status: "unknown", result: "\u7F3A\u5C11\u9996\u9875\u771F\u5B9E HTML\uFF0C\u672A\u68C0\u67E5\u5B9E\u4F53 Schema \u5B8C\u6574\u5EA6", evidence: [] };
  }
  const org = input.homeJsonLd;
  const notes = [];
  const proofs = [];
  if (!org.hasOrganization) {
    notes.push("\u9996\u9875\u672A\u58F0\u660E Organization / Corporation / LocalBusiness \u7ED3\u6784\u5316\u4E3B\u4F53");
    proofs.push(...ev("Organization \u8282\u70B9", "\u672A\u58F0\u660E"));
  } else {
    const missingOrgFields = [];
    if (org.sameAsDomains.length === 0) missingOrgFields.push("sameAs\uFF08\u5916\u90E8\u5B98\u65B9\u8D26\u53F7/\u767E\u79D1\uFF09");
    if (!org.hasAddress) missingOrgFields.push("address\uFF08\u529E\u516C\u5730\u5740\uFF09");
    if (!org.hasTelephone) missingOrgFields.push("telephone\uFF08\u8054\u7CFB\u7535\u8BDD\uFF09");
    if (!org.hasFoundingDate) missingOrgFields.push("foundingDate\uFF08\u6210\u7ACB\u65F6\u95F4\uFF09");
    if (missingOrgFields.length > 0) {
      notes.push(`Organization \u4E3B\u4F53\u7F3A\u5C11\uFF1A${missingOrgFields.join("\u3001")}`);
      proofs.push(...ev("\u7F3A\u5931\u4E3B\u4F53\u5B57\u6BB5", missingOrgFields.join("\u3001")));
    } else {
      proofs.push(...ev("Organization \u5B57\u6BB5", "name / sameAs / address / telephone / foundingDate \u9F50\u5907"));
    }
  }
  const allJsonLds = [org, ...input.extraJsonLds];
  const hasAnyArticle = allJsonLds.some((j) => j.hasArticleNode);
  const articleAuthorTypes = new Set(allJsonLds.flatMap((j) => j.articleAuthorTypes));
  if (hasAnyArticle && !articleAuthorTypes.has("Person")) {
    const onlyOrg = articleAuthorTypes.has("Organization");
    notes.push(
      onlyOrg ? "Article \u7ED3\u6784\u5316\u6570\u636E\u7684 author \u4EC5\u6307\u5411\u673A\u6784\u4E3B\u4F53\uFF0C\u7F3A\u5C11\u53EF\u6838\u9A8C\u7684\u4E2A\u4EBA\u4F5C\u8005\u6216\u7F16\u8F91/\u5BA1\u6838\u56E2\u961F\u7F72\u540D" : "Article \u7ED3\u6784\u5316\u6570\u636E\u672A\u58F0\u660E\u4E2A\u4EBA\u4F5C\u8005\uFF08Person\uFF09\u7F72\u540D"
    );
    proofs.push(...ev("Article \u4F5C\u8005\u7C7B\u578B", onlyOrg ? "\u4EC5 Organization" : "\u672A\u58F0\u660E Person"));
  }
  if (notes.length > 0) {
    return {
      ...base,
      status: "info",
      result: notes.join("\uFF1B"),
      evidence: proofs.slice(0, 4)
    };
  }
  return {
    ...base,
    status: "pass",
    result: "Organization \u6838\u5FC3\u4E3B\u4F53\u5B57\u6BB5\u4E0E\u5185\u5BB9\u4F5C\u8005\u7F72\u540D\u4FE1\u53F7\u5B8C\u6574",
    evidence: proofs.slice(0, 4)
  };
}
function evaluateAnalyticsTracking(input) {
  const base = {
    key: "analytics_tracking",
    title: "\u7EDF\u8BA1\u4E0E\u8F6C\u5316\u53EF\u6D4B\u91CF\u6027",
    category: "entity_and_measurement",
    impact: "\u672A\u90E8\u7F72\u7F51\u7AD9\u7EDF\u8BA1\u4E0E\u8F6C\u5316\u4E8B\u4EF6\u57CB\u70B9\u65F6\uFF0C\u65E0\u6CD5\u533A\u5206\u81EA\u7136\u641C\u7D22\u3001AI \u5F15\u64CE\u5F15\u6D41\u4E0E\u76F4\u63A5\u8BBF\u95EE\uFF0C\u4E5F\u96BE\u4EE5\u9A8C\u8BC1\u4F18\u5316\u524D\u540E\u7684\u7EBF\u7D22\u589E\u957F\u3002",
    recommendation: "\u63A5\u5165\u767E\u5EA6\u7EDF\u8BA1\u3001GA4\u3001Umami \u6216 Plausible \u7B49\u8F7B\u91CF\u7EDF\u8BA1\u5DE5\u5177\uFF0C\u5E76\u4E3A\u5173\u952E\u6309\u94AE/\u7559\u8D44\u8868\u5355\u914D\u7F6E\u4E8B\u4EF6\u7EDF\u8BA1\uFF1B\u5BF9\u65E0 Referer \u7684 App \u5185\u8BBF\u95EE\u53EF\u5728\u8868\u5355\u589E\u52A0\u201C\u4E86\u89E3\u6E20\u9053\u201D\u81EA\u8FF0\u9009\u9879\u3002"
  };
  if (!input.homeDoc) {
    return { ...base, status: "unknown", result: "\u7F3A\u5C11\u9996\u9875\u771F\u5B9E HTML\uFF0C\u672A\u68C0\u67E5\u7EDF\u8BA1\u4EE3\u7801", evidence: [] };
  }
  const detected = detectAnalyticsTools(input.homeDoc);
  if (detected.length > 0) {
    return {
      ...base,
      status: "pass",
      result: `\u5DF2\u68C0\u51FA\u7F51\u7AD9\u7EDF\u8BA1/\u5206\u6790\u811A\u672C\uFF1A${detected.join("\u3001")}`,
      evidence: ev("\u68C0\u51FA\u7EDF\u8BA1\u5DE5\u5177", detected.join("\u3001"))
    };
  }
  return {
    ...base,
    status: "info",
    result: "\u9996\u9875\u6E90\u7801\u672A\u68C0\u51FA\u5E38\u89C1\u7F51\u7AD9\u7EDF\u8BA1\u811A\u672C\uFF08\u82E5\u4F9D\u8D56\u670D\u52A1\u7AEF\u65E5\u5FD7\u6216\u5EF6\u8FDF\u52A0\u8F7D\u5BB9\u5668\u53EF\u5FFD\u7565\uFF09\uFF1B\u672A\u90E8\u7F72\u7EDF\u8BA1\u5C06\u96BE\u4EE5\u5F52\u56E0\u641C\u7D22\u4E0E AI \u5F15\u6D41\u6548\u679C",
    evidence: ev("\u5DF2\u626B\u63CF\u811A\u672C\u6570", `${input.homeDoc.scriptCount} \u4E2A`)
  };
}
function evaluateAiManifestSync(input) {
  const base = {
    key: "ai_manifest_sync",
    title: "AI \u53D1\u73B0\u6E05\u5355\u4E0E Sitemap \u53E3\u5F84\u540C\u6B65",
    category: "china_seo",
    impact: "\u9996\u9875\u5DF2\u66F4\u65B0\u6807\u9898\u3001\u4E1A\u52A1\u5B9A\u4F4D\u6216\u4FEE\u6539\u65E5\u671F\uFF0C\u4F46 llms.txt \u6216 sitemap <lastmod> \u4ECD\u505C\u7559\u5728\u65E7\u7248\u672C\u65F6\uFF0C\u641C\u7D22\u5F15\u64CE\u4E0E\u5927\u6A21\u578B\u53EF\u80FD\u6293\u5230\u8FC7\u671F\u53E3\u5F84\u3002",
    recommendation: "\u5728\u53D1\u7248\u6216\u6784\u5EFA\u811A\u672C\u4E2D\u4FDD\u6301\u9996\u9875 title/H1\u3001JSON-LD dateModified\u3001llms.txt \u4E0E sitemap.xml <lastmod> \u540C\u6B65\u66F4\u65B0\u3002"
  };
  if (!input.homeDoc || !input.finalUrl) {
    return { ...base, status: "unknown", result: "\u7F3A\u5C11\u9996\u9875\u771F\u5B9E HTML\uFF0C\u672A\u6BD4\u5BF9\u53D1\u73B0\u6E05\u5355\u540C\u6B65\u60C5\u51B5", evidence: [] };
  }
  const title = (input.homeDoc.title ?? "").trim();
  const h1 = (input.homeDoc.headings.find((h) => h.level === 1)?.text ?? "").trim();
  const jsonLdDate = (input.homeJsonLd?.dateModifiedValues ?? []).map((v) => v.match(/(\d{4}-\d{2}-\d{2})/)?.[1] ?? null).find((v) => Boolean(v)) ?? null;
  const sitemapDate = input.sitemapHtml ? extractHomepageSitemapLastmod(input.sitemapHtml, input.finalUrl) : null;
  const llmsText = input.llmsText?.trim() ? input.llmsText : null;
  if (!llmsText && !sitemapDate) {
    return {
      ...base,
      status: "not_applicable",
      result: "\u672A\u914D\u7F6E llms.txt \u6216\u9996\u9875 sitemap <lastmod>\uFF0C\u8DF3\u8FC7\u53E3\u5F84\u540C\u6B65\u6BD4\u5BF9",
      evidence: []
    };
  }
  const notes = [];
  const proofs = [];
  if (llmsText) {
    const llmsLower = llmsText.toLowerCase();
    const titleSegments = `${title} ${h1}`.split(/[｜|—–\-·•,，。！？!?：:\s]{1,10}/).map((s) => s.trim()).filter((s) => s.length >= 3 && !/^本地测试$/i.test(s));
    const uniqueSegments = [...new Set(titleSegments)].slice(0, 8);
    if (uniqueSegments.length >= 2) {
      const matched = uniqueSegments.filter((seg) => llmsLower.includes(seg.toLowerCase()));
      if (matched.length / uniqueSegments.length < 0.25) {
        notes.push(`llms.txt \u4E0E\u9996\u9875\u6700\u65B0\u6807\u9898/H1 \u5B58\u5728\u53E3\u5F84\u6F02\u79FB\uFF08\u9996\u9875 ${uniqueSegments.length} \u4E2A\u6838\u5FC3\u77ED\u8BED\u4EC5\u547D\u4E2D ${matched.length} \u4E2A\uFF09`);
        proofs.push(...ev("llms.txt \u77ED\u8BED\u547D\u4E2D", `${matched.length}/${uniqueSegments.length}`));
      }
    }
    if (jsonLdDate) {
      const llmsDate = llmsText.match(/(\d{4}-\d{2}-\d{2})/)?.[1] ?? null;
      if (llmsDate && llmsDate < jsonLdDate) {
        notes.push(`llms.txt \u6807\u6CE8\u65E5\u671F\uFF08${llmsDate}\uFF09\u843D\u540E\u4E8E\u9996\u9875\u66F4\u65B0\u65E5\u671F\uFF08${jsonLdDate}\uFF09`);
        proofs.push(...ev("llms.txt \u65E5\u671F", `${llmsDate} < ${jsonLdDate}`));
      }
    }
  }
  if (jsonLdDate && sitemapDate && sitemapDate !== jsonLdDate) {
    notes.push(`sitemap.xml \u9996\u9875 <lastmod>\uFF08${sitemapDate}\uFF09\u4E0E\u9996\u9875 JSON-LD dateModified\uFF08${jsonLdDate}\uFF09\u4E0D\u4E00\u81F4`);
    proofs.push(...ev("\u65E5\u671F\u5DEE\u5F02", `sitemap ${sitemapDate} vs dateModified ${jsonLdDate}`));
  }
  if (notes.length > 0) {
    return {
      ...base,
      status: "info",
      result: notes.join("\uFF1B"),
      evidence: proofs.slice(0, 4)
    };
  }
  return {
    ...base,
    status: "pass",
    result: "\u9996\u9875\u6807\u9898/\u66F4\u65B0\u65E5\u671F\u4E0E llms.txt\u3001sitemap.xml \u4FDD\u6301\u540C\u6B65\uFF0C\u65E0\u660E\u663E\u53E3\u5F84\u6F02\u79FB",
    evidence: [
      ...jsonLdDate ? ev("\u9996\u9875 dateModified", jsonLdDate) : [],
      ...sitemapDate ? ev("sitemap lastmod", sitemapDate) : []
    ]
  };
}
function evaluateWebsiteSupplementalChecks(input) {
  const isChinese = input.homeDoc ? isChineseHtmlDocument(input.homeDoc) : false;
  return [
    evaluateTlsBaiduRsa(input, isChinese),
    evaluateBaiduVerifyConflict(input),
    evaluateContentLayerDepth(input),
    evaluateTdkChinaSeo(input, isChinese),
    evaluateBaiduDateUpdate(input, isChinese),
    evaluateEntitySchemaCompleteness(input),
    evaluateAnalyticsTracking(input),
    evaluateAiManifestSync(input)
  ];
}

// ../../apps/web/lib/key-social-hub/geo/website-check/collect.ts
var PAGE_TIMEOUT_MS = 8e3;
var RSA_FALLBACK_TIMEOUT_MS = 3e3;
var RESOURCE_LIMIT = 5;
var EXTRA_PAGE_LIMIT = 4;
var LLMS_LINK_LIMIT = 5;
var BAIDU_VERIFY_FILE_LIMIT = 3;
var CRAWLER_PROBE_CONCURRENCY = 2;
var OWN_USER_AGENT = "KeyGEOWebsiteCheck/1.0 (+https://www.keygeo.cn/)";
var AI_CRAWLER_PROBES = [
  { agent: "GPTBot", label: "GPTBot\uFF08OpenAI\uFF09", userAgent: "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; GPTBot/1.1; +https://openai.com/gptbot" },
  { agent: "OAI-SearchBot", label: "OAI-SearchBot\uFF08ChatGPT \u641C\u7D22\uFF09", userAgent: "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot" },
  { agent: "ClaudeBot", label: "ClaudeBot\uFF08Anthropic\uFF09", userAgent: "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; ClaudeBot/1.0; +claudebot@anthropic.com)" },
  { agent: "PerplexityBot", label: "PerplexityBot\uFF08Perplexity\uFF09", userAgent: "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)" },
  { agent: "Bytespider", label: "Bytespider\uFF08\u5B57\u8282\u8DF3\u52A8\uFF09", userAgent: "Mozilla/5.0 (Linux; Android 5.0) AppleWebKit/537.36 (KHTML, like Gecko) Mobile Safari/537.36 (compatible; Bytespider; spider-feedback@bytedance.com)" },
  { agent: "Baiduspider", label: "Baiduspider\uFF08\u767E\u5EA6\uFF09", userAgent: "Mozilla/5.0 (compatible; Baiduspider/2.0; +http://www.baidu.com/search/spider.html)" }
];
var WEBSITE_TARGET_OUTSIDE = "\u5730\u5740\u8DF3\u8F6C\u8D85\u51FA\u6307\u5B9A\u7F51\u7AD9\u8303\u56F4";
var WEBSITE_TARGET_UNAVAILABLE = "\u6307\u5B9A\u7F51\u7AD9\u672A\u901A\u8FC7\u5B89\u5168\u8BBF\u95EE\u68C0\u67E5";
var WebsiteTargetScopeError = class extends Error {
  constructor(reason = WEBSITE_TARGET_OUTSIDE) {
    super(reason);
  }
};
function fetchProbe(url, options, control) {
  const fetchImpl = async (input, init) => {
    await control.assertActive?.();
    init?.signal?.throwIfAborted();
    return fetch(input, init);
  };
  return safeFetch(url, { ...options, signal: control.signal }, { timeoutMs: PAGE_TIMEOUT_MS, fetchImpl, assertTarget: control.assertTarget });
}
async function withProbe(control, work) {
  if (!control.probeTimeoutMs) return work(control.signal);
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(new Error("\u7F51\u7AD9\u5355\u9875\u8BFB\u53D6\u8D85\u65F6")), control.probeTimeoutMs);
  const signal = control.signal ? AbortSignal.any([control.signal, controller.signal]) : controller.signal;
  try {
    return await abortable(() => work(signal), signal);
  } finally {
    clearTimeout(timer);
  }
}
async function abortable(work, signal) {
  signal?.throwIfAborted();
  if (!signal) return work();
  let abort = () => {
  };
  try {
    return await Promise.race([work(), new Promise((_, reject) => {
      abort = () => reject(signal.reason);
      signal.addEventListener("abort", abort, { once: true });
      if (signal.aborted) abort();
    })]);
  } finally {
    signal.removeEventListener("abort", abort);
  }
}
function rethrowControl(error, control) {
  if (!control.probeTimeoutMs) return;
  control.signal?.throwIfAborted();
  if (error instanceof WebsiteTargetScopeError || isApiError(error) && [401, 403].includes(error.status)) throw error;
}
async function readBoundedBody(response, maxBytes, signal) {
  const declared = response.headers.get("content-length");
  if (declared && Number(declared) > maxBytes) throw new Error("RESPONSE_TOO_LARGE");
  const reader = response.body?.getReader();
  if (!reader) return "";
  const chunks = [];
  let total = 0;
  try {
    for (; ; ) {
      const { done, value } = await abortable(() => reader.read(), signal);
      if (done) break;
      if (!value) continue;
      total += value.byteLength;
      if (total > maxBytes) {
        await reader.cancel();
        throw new Error("RESPONSE_TOO_LARGE");
      }
      chunks.push(value);
    }
  } finally {
    if (signal?.aborted) void reader.cancel().catch(() => {
    });
    reader.releaseLock();
  }
  return new TextDecoder().decode(Buffer.concat(chunks));
}
async function captureWebsiteCheckPage(url, control = {}, fetcher = fetchProbe, userAgent = OWN_USER_AGENT) {
  return withProbe(control, async (signal) => {
    const response = await fetcher(url, {
      headers: { "User-Agent": userAgent, Accept: "text/html,application/xhtml+xml,application/json,text/plain,application/xml,text/xml,*/*" }
    }, { ...control, signal });
    const html = await readBoundedBody(response, MAX_SCAN_HTML_BYTES, control.probeTimeoutMs ? signal : void 0);
    return describePageResponse(response, html, url);
  });
}
async function capture(url, capturePage, control) {
  try {
    return { page: await withProbe(control, () => capturePage(url)), reason: null };
  } catch (error) {
    rethrowControl(error, control);
    return { page: null, reason: error instanceof WebsiteTargetScopeError ? error.message : "\u8BFB\u53D6\u5931\u8D25\u3001\u8D85\u65F6\u6216\u54CD\u5E94\u8D85\u8FC7\u9650\u5236" };
  }
}
function declaredSitemap(robots, fallback) {
  if (!robots.page || robots.page.status < 200 || robots.page.status >= 300) return fallback;
  for (const line of robots.page.html.split("\n")) {
    const colon = line.indexOf(":");
    if (colon < 0 || line.slice(0, colon).trim().toLowerCase() !== "sitemap") continue;
    try {
      const value = new URL(line.slice(colon + 1).trim(), fallback);
      if (["http:", "https:"].includes(value.protocol)) return value.href;
    } catch {
    }
  }
  return fallback;
}
function sameSite(first, second) {
  const normalize = (value) => new URL(value).hostname.toLowerCase().replace(/^www\./, "");
  return normalize(first) === normalize(second);
}
function selectExtraPages(homepage) {
  const candidates = [];
  for (const match of homepage.html.matchAll(/<a\b[^>]{0,500}href=["']([^"']{1,2000})["'][^>]{0,500}>([\s\S]{0,200}?)<\/a>/gi)) {
    try {
      const url = new URL(match[1], homepage.finalUrl);
      if (!["http:", "https:"].includes(url.protocol) || !sameSite(url.href, homepage.finalUrl)) continue;
      url.hash = "";
      const text = `${match[1]} ${match[2].replace(/<[^>]{1,500}>/g, " ")}`;
      const kind = /关于|about/i.test(text) ? "about" : /联系|contact/i.test(text) ? "contact" : /pricing|price|plans?|报价|价格|套餐|收费/i.test(text) ? "pricing" : /faq|help|常见问题|问答/i.test(text) ? "faq" : /docs?|methodology|guide|方法论|文档/i.test(text) ? "docs" : /compare|vs|对比/i.test(text) ? "compare" : /新闻|资讯|博客|文章|blog|news|article/i.test(text) ? "article" : null;
      if (!kind || url.href === homepage.finalUrl) continue;
      const priorityMap = {
        about: 0,
        contact: 1,
        pricing: 2,
        faq: 3,
        docs: 4,
        compare: 5,
        article: 6
      };
      if (!candidates.some((candidate) => candidate.url === url.href)) {
        candidates.push({ url: url.href, kind, priority: priorityMap[kind] });
      }
    } catch {
    }
  }
  const sorted = candidates.sort((a, b) => a.priority - b.priority);
  const picked = [];
  const seenKinds = /* @__PURE__ */ new Set();
  for (const item of sorted) {
    if (picked.length >= EXTRA_PAGE_LIMIT) break;
    if (!seenKinds.has(item.kind)) {
      seenKinds.add(item.kind);
      picked.push({ url: item.url, kind: item.kind });
    }
  }
  for (const item of sorted) {
    if (picked.length >= EXTRA_PAGE_LIMIT) break;
    if (!picked.some((p) => p.url === item.url)) picked.push({ url: item.url, kind: item.kind });
  }
  return picked;
}
function selectResources(homepage) {
  const urls = [];
  const add = (raw) => {
    if (!raw) return;
    try {
      const url = new URL(raw, homepage.finalUrl);
      if (["http:", "https:"].includes(url.protocol) && !urls.includes(url.href)) urls.push(url.href);
    } catch {
    }
  };
  for (const match of homepage.html.matchAll(/<script\b[^>]{0,500}src=["']([^"']{1,2000})["'][^>]{0,500}>/gi)) add(match[1]);
  for (const match of homepage.html.matchAll(/<link\b[^>]{0,500}href=["']([^"']{1,2000})["'][^>]{0,500}>/gi)) {
    if (/rel=["'][^"']{0,100}stylesheet/i.test(match[0])) add(match[1]);
  }
  for (const match of homepage.html.matchAll(/<img\b[^>]{0,500}src=["']([^"']{1,2000})["'][^>]{0,500}>/gi)) add(match[1]);
  return urls.slice(0, RESOURCE_LIMIT);
}
async function probeCrawler(url, probe, capturePage, control) {
  const base = { agent: probe.agent, label: probe.label };
  try {
    const page = await withProbe(control, () => capturePage(url, probe.userAgent));
    return { ...base, status: page.status, challenge: isSourceAccessChallenge(page.html), textLength: extractBodyText(page.html).trim().length, offsite: false, reason: null };
  } catch (error) {
    control.signal?.throwIfAborted();
    const offsite = error instanceof WebsiteTargetScopeError || isApiError(error) && [400, 403].includes(error.status);
    return { ...base, status: null, challenge: false, textLength: null, offsite, reason: offsite ? "\u88AB\u8DF3\u8F6C\u5230\u7AD9\u5916\u6216\u4E0D\u5B89\u5168\u5730\u5740" : "\u8BFB\u53D6\u5931\u8D25\u6216\u8D85\u65F6" };
  }
}
async function probeCrawlers(url, capturePage, control) {
  const results = new Array(AI_CRAWLER_PROBES.length);
  let next = 0;
  const worker = async () => {
    while (next < AI_CRAWLER_PROBES.length) {
      const index = next++;
      results[index] = await probeCrawler(url, AI_CRAWLER_PROBES[index], capturePage, control);
    }
  };
  await Promise.all(Array.from({ length: CRAWLER_PROBE_CONCURRENCY }, worker));
  return results;
}
function selectLlmsLinks(llms) {
  if (!llms.page || llms.page.status < 200 || llms.page.status >= 300 || llms.page.html.trimStart().startsWith("<")) return { total: 0, offsite: 0, urls: [] };
  const seen = /* @__PURE__ */ new Set();
  let offsite = 0;
  for (const match of llms.page.html.matchAll(/\[[^\]\n]{0,200}\]\(\s*<?([^)\s>]{1,2000})>?(?:\s+"[^"\n]{0,200}")?\s*\)/g)) {
    try {
      const url = new URL(match[1], llms.page.finalUrl);
      if (!["http:", "https:"].includes(url.protocol)) continue;
      url.hash = "";
      if (seen.has(url.href)) continue;
      seen.add(url.href);
      if (!sameSite(url.href, llms.page.finalUrl)) offsite++;
    } catch {
    }
  }
  const urls = [...seen].filter((url) => sameSite(url, llms.page.finalUrl));
  return { total: seen.size, offsite, urls: urls.slice(0, LLMS_LINK_LIMIT) };
}
async function inspectResource(url, control) {
  try {
    let response = await fetchProbe(url, { method: "HEAD", headers: { "User-Agent": OWN_USER_AGENT } }, control);
    if ([405, 501].includes(response.status)) {
      await response.body?.cancel();
      response = await fetchProbe(url, { headers: { "User-Agent": OWN_USER_AGENT, Range: "bytes=0-0" } }, control);
    }
    await response.body?.cancel();
    return { url, status: response.status, reason: null };
  } catch (error) {
    rethrowControl(error, control);
    return { url, status: null, reason: "\u8BFB\u53D6\u5931\u8D25\u6216\u8D85\u65F6" };
  }
}
var RSA_FALLBACK_CIPHERS = "ECDHE-RSA-AES128-GCM-SHA256:ECDHE-RSA-AES256-GCM-SHA384:AES128-GCM-SHA256:AES256-GCM-SHA384:RSA";
function probeTls12RsaFallback(host, port, signal) {
  if (signal?.aborted) return Promise.resolve(null);
  return new Promise((resolve) => {
    let settled = false;
    const finish = (value) => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      signal?.removeEventListener("abort", abort);
      socket.destroy();
      resolve(value);
    };
    const abort = () => finish(null);
    const socket = connectTls({
      host,
      port,
      servername: host,
      rejectUnauthorized: true,
      minVersion: "TLSv1.2",
      maxVersion: "TLSv1.2",
      ciphers: RSA_FALLBACK_CIPHERS,
      timeout: RSA_FALLBACK_TIMEOUT_MS
    });
    const timer = setTimeout(() => finish(null), RSA_FALLBACK_TIMEOUT_MS);
    signal?.addEventListener("abort", abort, { once: true });
    socket.once("secureConnect", () => {
      if (!socket.authorized) return finish(false);
      const peer = socket.getPeerCertificate(true);
      const cipher = socket.getCipher();
      const keyType = classifyTlsKeyType({
        cipherName: cipher?.name ?? null,
        asn1Curve: peer?.asn1Curve ?? null,
        nistCurve: peer?.nistCurve ?? null,
        modulus: peer?.modulus ?? null,
        bits: typeof peer?.bits === "number" ? peer.bits : null
      });
      finish(keyType === "rsa");
    });
    socket.once("timeout", () => finish(null));
    socket.once("error", (error) => {
      const code = String(error.code ?? "");
      const msg = String(error.message ?? "");
      const handshakeRejected = /HANDSHAKE_FAILURE|NO_SHARED_CIPHER|ALERT_HANDSHAKE|UNSUPPORTED_PROTOCOL|PROTOCOL_VERSION|WRONG_VERSION|EPROTO/i.test(`${code} ${msg}`);
      finish(handshakeRejected ? false : null);
    });
  });
}
async function inspectWebsiteCertificate(urlString, { signal, assertActive, assertTarget } = {}) {
  signal?.throwIfAborted();
  if (assertTarget) assertTarget(new URL(urlString));
  const url = await validateUrl(urlString);
  await assertActive?.();
  signal?.throwIfAborted();
  if (url.protocol !== "https:") return { status: "unknown", validTo: null, reason: "\u975E HTTPS \u5730\u5740" };
  const host = url.hostname;
  const port = Number(url.port || 443);
  const primary = await new Promise((resolve) => {
    let settled = false;
    const finish = (value) => {
      if (settled) return;
      settled = true;
      signal?.removeEventListener("abort", abort);
      socket.destroy();
      resolve(value);
    };
    const abort = () => finish({ status: "unknown", validTo: null, reason: "\u8BC1\u4E66\u68C0\u67E5\u5DF2\u505C\u6B62" });
    const socket = connectTls({
      host,
      port,
      servername: host,
      rejectUnauthorized: true,
      timeout: PAGE_TIMEOUT_MS
    });
    signal?.addEventListener("abort", abort, { once: true });
    socket.once("secureConnect", () => {
      if (!socket.authorized) return finish({ status: "invalid", validTo: null, reason: "\u8BC1\u4E66\u6821\u9A8C\u672A\u901A\u8FC7" });
      const certificate = socket.getPeerCertificate(true);
      const cipher = socket.getCipher();
      const protocol = socket.getProtocol();
      const keyType = classifyTlsKeyType({
        cipherName: cipher?.name ?? null,
        asn1Curve: certificate?.asn1Curve ?? null,
        nistCurve: certificate?.nistCurve ?? null,
        modulus: certificate?.modulus ?? null,
        bits: typeof certificate?.bits === "number" ? certificate.bits : null
      });
      finish({
        status: "valid",
        validTo: typeof certificate.valid_to === "string" ? certificate.valid_to : null,
        reason: null,
        keyType,
        bits: typeof certificate.bits === "number" ? certificate.bits : null,
        curve: certificate.nistCurve || certificate.asn1Curve || null,
        issuerCn: certificate.issuer?.CN ?? null,
        cipherName: cipher?.name ?? null,
        protocol: protocol ?? null
      });
    });
    socket.once("timeout", () => finish({ status: "unknown", validTo: null, reason: "\u8BC1\u4E66\u8FDE\u63A5\u8D85\u65F6" }));
    socket.once("error", (error) => {
      const code = String(error.code ?? "");
      const certificateError = /CERT|TLS|SSL|UNABLE_TO|SELF_SIGNED|EXPIRED/i.test(code);
      finish({ status: certificateError ? "invalid" : "unknown", validTo: null, reason: certificateError ? "\u8BC1\u4E66\u6821\u9A8C\u672A\u901A\u8FC7" : "\u8BC1\u4E66\u8FDE\u63A5\u5931\u8D25" });
    });
  });
  if (primary.status === "valid" && primary.keyType === "ecdsa" && !signal?.aborted) {
    const rsaFallbackSupported = await probeTls12RsaFallback(host, port, signal);
    return { ...primary, rsaFallbackSupported };
  }
  return primary;
}
function selectBaiduVerifyFileUrls(homepage, origin) {
  if (!homepage) return [];
  const doc = inspectHtmlDocument(homepage.html);
  const codes = extractBaiduVerifyCodes(doc);
  if (codes.length < 2) return [];
  const urls = [];
  for (const code of codes) {
    if (!BAIDU_VERIFY_CODE_RE.test(code)) continue;
    urls.push(`${origin}/baidu_verify_${code}.html`);
    if (urls.length >= BAIDU_VERIFY_FILE_LIMIT) break;
  }
  return urls;
}
async function collectWebsiteCheckSnapshot(requestedUrl, deps = {}) {
  const { signal, assertActive } = deps;
  signal?.throwIfAborted();
  const stopped = (homepage2, certificate2) => ({
    requestedUrl,
    homepage: homepage2,
    robots: homepage2,
    sitemap: homepage2,
    llms: homepage2,
    aiPlugin: homepage2,
    aiSummary: { page: null, reason: "\u5DF2\u7531 MCP Server Card \u63A2\u6D4B\u66FF\u4EE3" },
    mcpServerCard: homepage2,
    extraPages: [],
    resources: [],
    certificate: certificate2
  });
  try {
    await (deps.validate ?? validateUrl)(requestedUrl);
  } catch (error) {
    if (!deps.assertTarget || !isApiError(error) || ![400, 403].includes(error.status)) throw error;
    signal?.throwIfAborted();
    return stopped({ page: null, reason: WEBSITE_TARGET_UNAVAILABLE }, { status: "unknown", validTo: null, reason: WEBSITE_TARGET_UNAVAILABLE });
  }
  const checkLease = async () => {
    await assertActive?.();
    signal?.throwIfAborted();
  };
  await checkLease();
  const capturePage = deps.capture ?? ((url, userAgent) => captureWebsiteCheckPage(url, deps, fetchProbe, userAgent));
  const certificate = deps.certificate ?? ((url) => withProbe(deps, (signal2) => inspectWebsiteCertificate(url, { ...deps, signal: signal2 })));
  const resourceInspector = deps.resource ?? ((url) => withProbe(deps, (signal2) => inspectResource(url, { ...deps, signal: signal2 })));
  const linkInspector = deps.link ?? resourceInspector;
  const homepageStartedAt = Date.now();
  const [homepage, certificateResult] = await Promise.all([
    capture(requestedUrl, capturePage, deps),
    withProbe(deps, () => certificate(requestedUrl)).catch((error) => {
      rethrowControl(error, deps);
      return { status: "unknown", validTo: null, reason: "\u8BC1\u4E66\u68C0\u67E5\u5931\u8D25" };
    })
  ]);
  const homepageResponseMs = homepage.page ? Math.max(1, Date.now() - homepageStartedAt) : null;
  await checkLease();
  if (homepage.reason === WEBSITE_TARGET_OUTSIDE) {
    return stopped(homepage, certificateResult);
  }
  const pending = { page: null, reason: "\u68C0\u67E5\u5C1A\u672A\u5B8C\u6210" };
  const selectableHome = homepage.page && homepage.page.status >= 200 && homepage.page.status < 300 ? homepage.page : null;
  const partial = {
    ...stopped(pending, certificateResult),
    homepage,
    ...homepageResponseMs !== null ? { homepageResponseMs } : {},
    extraPages: selectableHome ? selectExtraPages(selectableHome).map((link) => ({ ...pending, kind: link.kind })) : [],
    resources: selectableHome ? selectResources(selectableHome).map((url) => ({ url, status: null, reason: pending.reason })) : []
  };
  deps.onSnapshot?.(partial);
  const baseUrl = homepage.page?.finalUrl ?? requestedUrl;
  const origin = new URL(baseUrl).origin;
  const probeHome = selectableHome && !isSourceAccessChallenge(selectableHome.html) ? selectableHome : null;
  const [robots, llms, aiPlugin, mcpServerCard, crawlerProbes] = await Promise.all([
    capture(`${origin}/robots.txt`, capturePage, deps),
    capture(`${origin}/llms.txt`, capturePage, deps),
    capture(`${origin}/.well-known/ai-plugin.json`, capturePage, deps),
    capture(`${origin}/.well-known/mcp/server-card.json`, capturePage, deps),
    probeHome ? probeCrawlers(probeHome.finalUrl, capturePage, deps) : Promise.resolve(void 0)
  ]);
  const aiSummary = { page: null, reason: "\u5DF2\u7531 MCP Server Card \u63A2\u6D4B\u66FF\u4EE3" };
  await checkLease();
  deps.onSnapshot?.({ ...partial, robots, llms, aiPlugin, aiSummary, mcpServerCard, ...crawlerProbes ? { crawlerProbes } : {} });
  const sitemapUrl = declaredSitemap(robots, `${origin}/sitemap.xml`);
  const extraLinks = homepage.page && homepage.page.status >= 200 && homepage.page.status < 300 ? selectExtraPages(homepage.page) : [];
  const resourceUrls = homepage.page && homepage.page.status >= 200 && homepage.page.status < 300 ? selectResources(homepage.page) : [];
  const llmsLinkPlan = selectLlmsLinks(llms);
  const baiduVerifyUrls = selectBaiduVerifyFileUrls(probeHome, origin);
  const inspectSafely = (inspector) => (url) => withProbe(deps, () => inspector(url)).catch((error) => {
    rethrowControl(error, deps);
    return { url, status: null, reason: "\u8BFB\u53D6\u5931\u8D25\u6216\u8D85\u65F6" };
  });
  const [sitemap, extraPages, resources, llmsChecked, baiduVerifyFiles] = await Promise.all([
    capture(sitemapUrl, capturePage, deps),
    Promise.all(extraLinks.map(async (link) => ({ ...await capture(link.url, capturePage, deps), kind: link.kind }))),
    Promise.all(resourceUrls.map(inspectSafely(resourceInspector))),
    Promise.all(llmsLinkPlan.urls.map(inspectSafely(linkInspector))),
    Promise.all(baiduVerifyUrls.map(inspectSafely(resourceInspector)))
  ]);
  await checkLease();
  const llmsLinks = llmsLinkPlan.total ? { total: llmsLinkPlan.total, offsite: llmsLinkPlan.offsite, checked: llmsChecked } : void 0;
  return {
    requestedUrl,
    homepage,
    robots,
    sitemap,
    llms,
    aiPlugin,
    aiSummary,
    mcpServerCard,
    extraPages,
    resources,
    certificate: certificateResult,
    ...crawlerProbes ? { crawlerProbes } : {},
    ...llmsLinks ? { llmsLinks } : {},
    ...baiduVerifyFiles.length ? { baiduVerifyFiles } : {},
    ...homepageResponseMs !== null ? { homepageResponseMs } : {}
  };
}

// ../../apps/web/lib/key-social-hub/geo/website-check/contracts.ts
var WEBSITE_CHECK_RULES_VERSION = "website-check-v1";
var WEBSITE_CHECK_TOTAL = 32;
var WEBSITE_CHECK_GROUPS = [
  { key: "discovery", title: "\u53EF\u53D1\u73B0\u4E0E\u8BBF\u95EE" },
  { key: "meta", title: "Meta \u4E0E Schema" },
  { key: "content", title: "\u5185\u5BB9\u53EF\u8BFB\u4E0E\u53EF\u5F15\u7528" },
  { key: "trust", title: "\u54C1\u724C\u4E0E\u4FE1\u4EFB" },
  { key: "resources", title: "\u6E32\u67D3\u3001\u8D44\u6E90\u4E0E\u5B89\u5168\u7EBF\u7D22" },
  { key: "freshness", title: "\u65B0\u9C9C\u5EA6\u4E0E\u5F52\u56E0" }
];
var WEBSITE_CHECK_DEFINITIONS = [
  { key: "http_status", group: "discovery", title: "\u9996\u9875 HTTP \u53EF\u8FBE\u6027", impact: "\u9996\u9875\u6253\u4E0D\u5F00\uFF0C\u8BBF\u5BA2\u548C\u722C\u866B\u5C31\u770B\u4E0D\u5230\u7F51\u7AD9\u5185\u5BB9\uFF0C\u540E\u9762\u7684\u68C0\u67E5\u4E5F\u4F1A\u53D7\u5F71\u54CD\u3002", recommendation: "\u68C0\u67E5\u7F51\u7AD9\u662F\u5426\u6B63\u5E38\u8FD0\u884C\uFF0C\u4EE5\u53CA\u662F\u5426\u8BEF\u62E6\u4E86\u516C\u5F00\u8BBF\u95EE\uFF0C\u8BA9\u9996\u9875\u80FD\u591F\u6B63\u5E38\u6253\u5F00\u3002" },
  { key: "final_url", group: "discovery", title: "\u6700\u7EC8 URL \u4E0E\u91CD\u5B9A\u5411", impact: "\u7F51\u5740\u8DF3\u8F6C\u5230\u6B63\u786E\u7684\u5B98\u7F51\u9875\u9762\uFF0C\u8BBF\u5BA2\u548C\u722C\u866B\u624D\u5BB9\u6613\u627E\u5230\u9700\u8981\u7684\u5185\u5BB9\u3002", recommendation: "\u8BA9\u65E7\u7F51\u5740\u548C\u5176\u4ED6\u5165\u53E3\u81EA\u52A8\u8DF3\u8F6C\u5230\u6B63\u5F0F\u5B98\u7F51\u5730\u5740\u3002" },
  { key: "https", group: "discovery", title: "HTTPS \u542F\u7528", impact: "HTTPS \u53EF\u4EE5\u4FDD\u62A4\u8BBF\u5BA2\u4E0E\u7F51\u7AD9\u4E4B\u95F4\u4F20\u8F93\u7684\u4FE1\u606F\u3002", recommendation: "\u4E3A\u6B63\u5F0F\u5B98\u7F51\u542F\u7528 HTTPS\uFF0C\u5E76\u628A HTTP \u5730\u5740\u81EA\u52A8\u8DF3\u8F6C\u8FC7\u53BB\u3002" },
  { key: "robots_read", group: "discovery", title: "robots.txt \u53EF\u8BFB\u53D6", impact: "robots.txt \u7528\u6765\u544A\u8BC9\u722C\u866B\uFF0C\u7F51\u7AD9\u54EA\u4E9B\u5730\u65B9\u5141\u8BB8\u8BBF\u95EE\u3001\u54EA\u4E9B\u5730\u65B9\u4E0D\u5141\u8BB8\u3002", recommendation: "\u6309\u81EA\u5DF1\u7684\u5F00\u653E\u653F\u7B56\u8BBE\u7F6E robots.txt\uFF0C\u5E76\u68C0\u67E5\u5185\u5BB9\u662F\u5426\u6B63\u786E\uFF1B\u6CA1\u6709\u8FD9\u4E2A\u6587\u4EF6\u4E0D\u4E00\u5B9A\u662F\u95EE\u9898\u3002" },
  { key: "ai_crawlers", group: "discovery", title: "AI \u722C\u866B\u89C4\u5219\u4E0E\u5B9E\u9645\u8BBF\u95EE", impact: "\u7F51\u7AD9\u660E\u786E\u7981\u6B62\u67D0\u7C7B AI \u722C\u866B\uFF0C\u6216\u9632\u706B\u5899\u3001CDN \u6309\u8EAB\u4EFD\u628A AI \u722C\u866B\u6321\u5728\u95E8\u5916\uFF0C\u5B83\u5C31\u8BFB\u4E0D\u5230\u516C\u5F00\u5185\u5BB9\uFF1B\u540E\u4E00\u79CD\u60C5\u51B5\u7528\u6D4F\u89C8\u5668\u770B\u4E00\u5207\u6B63\u5E38\uFF0C\u5F88\u96BE\u5BDF\u89C9\u3002", recommendation: "\u5148\u5206\u6E05\u54EA\u4E9B\u89C4\u5219\u7528\u4E8E\u641C\u7D22\u3001\u7528\u6237\u8BBF\u95EE\u6216\u6A21\u578B\u8BAD\u7EC3\uFF0C\u518D\u5F00\u653E\u786E\u5B9E\u9700\u8981\u5F00\u653E\u7684\u90E8\u5206\uFF1B\u5B9E\u9645\u8BBF\u95EE\u88AB\u62E6\u65F6\uFF0C\u68C0\u67E5\u9632\u706B\u5899\u6216 CDN \u7684\u673A\u5668\u4EBA\u62E6\u622A\u8BBE\u7F6E\u3002\u672C\u9879\u6309\u4E3B\u6D41 AI \u722C\u866B\u7684\u8EAB\u4EFD\u6807\u8BC6\u6A21\u62DF\u8BBF\u95EE\u9996\u9875\uFF0C\u90E8\u5206\u9632\u706B\u5899\u8FD8\u4F1A\u6838\u9A8C\u6765\u6E90 IP\uFF0C\u771F\u5B9E\u722C\u866B\u7684\u7ED3\u679C\u53EF\u80FD\u4E0D\u540C\u3002" },
  { key: "sitemap", group: "discovery", title: "sitemap \u4E0E\u9996\u9875\u6536\u5F55", impact: "\u7AD9\u70B9\u5730\u56FE\u50CF\u4E00\u4EFD\u9875\u9762\u76EE\u5F55\uFF0C\u80FD\u5E2E\u52A9\u722C\u866B\u627E\u5230\u7F51\u7AD9\u5185\u5BB9\u3002", recommendation: "\u63D0\u4F9B\u80FD\u591F\u6B63\u5E38\u8BFB\u53D6\u7684\u7AD9\u70B9\u5730\u56FE\uFF0C\u5E76\u786E\u8BA4\u5176\u4E2D\u5305\u542B\u6B63\u5F0F\u9996\u9875\u5730\u5740\u3002" },
  { key: "llms", group: "discovery", title: "llms.txt", impact: "llms.txt \u662F\u4E00\u79CD\u8F83\u65B0\u7684\u5185\u5BB9\u76EE\u5F55\u683C\u5F0F\uFF0C\u6CA1\u6709\u5B83\u4E5F\u4E0D\u4EE3\u8868 AI \u65E0\u6CD5\u8BFB\u53D6\u6216\u6536\u5F55\u7F51\u7AD9\u3002", recommendation: "\u6709\u7CBE\u529B\u957F\u671F\u7EF4\u62A4\u65F6\uFF0C\u53EF\u4EE5\u6574\u7406\u6838\u5FC3\u9875\u9762\u94FE\u63A5\u548C\u7B80\u77ED\u4ECB\u7ECD\uFF0C\u5E76\u4FDD\u8BC1\u5176\u4E2D\u7684\u94FE\u63A5\u90FD\u80FD\u6253\u5F00\uFF1B\u8FD9\u9879\u4E0D\u662F\u5FC5\u6539\u9879\uFF0C\u4F46\u5DF2\u7ECF\u63D0\u4F9B\u7684\u8BDD\uFF0C\u6B7B\u94FE\u4F1A\u628A AI \u5F15\u5411\u6253\u4E0D\u5F00\u7684\u9875\u9762\u3002" },
  { key: "ai_discovery", group: "discovery", title: "AI \u53D1\u73B0\u7AEF\u70B9", impact: "\u8FD9\u7C7B\u6587\u4EF6\u7528\u6765\u4ECB\u7ECD\u7F51\u7AD9\u63D0\u4F9B\u7ED9 AI \u7684\u80FD\u529B\uFF0C\u6CA1\u6709\u5B83\u4E5F\u4E0D\u5F71\u54CD\u666E\u901A\u7F51\u9875\u7684\u8BFB\u53D6\u3002", recommendation: "\u53EA\u6709\u7F51\u7AD9\u786E\u5B9E\u63D0\u4F9B\u76F8\u5173\u80FD\u529B\u3001\u4E5F\u6709\u4EBA\u7EF4\u62A4\u65F6\u518D\u6DFB\u52A0\uFF1B\u8FD9\u9879\u4E0D\u662F\u5FC5\u6539\u9879\u3002" },
  { key: "title", group: "meta", title: "\u9875\u9762 title", impact: "\u9875\u9762\u6807\u9898\u80FD\u8BA9\u8BFB\u8005\u548C\u722C\u866B\u5FEB\u901F\u77E5\u9053\uFF0C\u8FD9\u4E2A\u9875\u9762\u4E3B\u8981\u8BB2\u4EC0\u4E48\u3002", recommendation: "\u7ED9\u9996\u9875\u5199\u4E00\u4E2A\u7B80\u77ED\u51C6\u786E\u7684\u6807\u9898\uFF0C\u8BF4\u660E\u6838\u5FC3\u4E1A\u52A1\uFF0C\u5E76\u4E0E\u5176\u4ED6\u9875\u9762\u533A\u5206\u5F00\u3002" },
  { key: "description", group: "meta", title: "Meta description", impact: "\u9875\u9762\u6458\u8981\u80FD\u5E2E\u52A9\u8BFB\u8005\u548C\u7A0B\u5E8F\u5FEB\u901F\u4E86\u89E3\u9996\u9875\u5185\u5BB9\u3002", recommendation: "\u8865\u5145\u4E00\u6BB5\u7B80\u77ED\u4ECB\u7ECD\uFF0C\u5185\u5BB9\u8981\u4E0E\u9996\u9875\u5B9E\u9645\u5C55\u793A\u7684\u4FE1\u606F\u4E00\u81F4\u3002" },
  { key: "canonical", group: "meta", title: "Canonical \u89C4\u8303\u5730\u5740", impact: "\u540C\u4E00\u5185\u5BB9\u6709\u591A\u4E2A\u7F51\u5740\u65F6\uFF0C\u9700\u8981\u8BF4\u660E\u4EE5\u54EA\u4E2A\u4E3A\u51C6\uFF0C\u907F\u514D\u8BA9\u4EBA\u548C\u7A0B\u5E8F\u6DF7\u6DC6\u3002", recommendation: "\u5982\u9700\u8BBE\u7F6E\u9996\u9009\u7F51\u5740\uFF0C\u8BF7\u6307\u5411\u6709\u5B9E\u9645\u5185\u5BB9\u7684\u6B63\u5F0F\u9875\u9762\uFF1B\u6CA1\u6709\u591A\u4E2A\u7248\u672C\u65F6\uFF0C\u6309\u7F51\u7AD9\u5B9E\u9645\u60C5\u51B5\u8BBE\u7F6E\u3002" },
  { key: "indexing", group: "meta", title: "\u9875\u9762\u7D22\u5F15\u6307\u4EE4", impact: "\u9875\u9762\u5982\u679C\u8BBE\u7F6E\u4E86 noindex\uFF0C\u9075\u5B88\u8FD9\u6761\u89C4\u5219\u7684\u641C\u7D22\u5F15\u64CE\u5C31\u4E0D\u4F1A\u628A\u5B83\u6536\u5F55\u8FDB\u641C\u7D22\u7ED3\u679C\u3002", recommendation: "\u5148\u786E\u8BA4\u9996\u9875\u662F\u5426\u5E0C\u671B\u51FA\u73B0\u5728\u641C\u7D22\u7ED3\u679C\u4E2D\uFF0C\u518D\u51B3\u5B9A\u662F\u5426\u4FDD\u7559 noindex\u3002" },
  { key: "open_graph", group: "meta", title: "Open Graph", impact: "\u522B\u4EBA\u5206\u4EAB\u7F51\u7AD9\u94FE\u63A5\u65F6\uFF0C\u8FD9\u4E9B\u4FE1\u606F\u4F1A\u5F71\u54CD\u9884\u89C8\u91CC\u663E\u793A\u7684\u6807\u9898\u548C\u7B80\u4ECB\u3002", recommendation: "\u8865\u9F50\u5206\u4EAB\u9884\u89C8\u7684\u6807\u9898\u548C\u7B80\u4ECB\uFF0C\u5E76\u6309\u9700\u8981\u8BBE\u7F6E\u56FE\u7247\u548C\u7F51\u5740\uFF0C\u5185\u5BB9\u8981\u4E0E\u9875\u9762\u4E00\u81F4\u3002" },
  { key: "language", group: "meta", title: "\u8BED\u8A00\u4E0E\u591A\u8BED\u8A00\u58F0\u660E", impact: "\u6807\u6E05\u9875\u9762\u8BED\u8A00\uFF0C\u53EF\u4EE5\u5E2E\u52A9\u6D4F\u89C8\u5668\u548C\u641C\u7D22\u5F15\u64CE\u7406\u89E3\u5185\u5BB9\uFF1B\u591A\u8BED\u8A00\u7F51\u7AD9\u8FD8\u9700\u8981\u8BF4\u660E\u5404\u7248\u672C\u4E4B\u95F4\u7684\u5173\u7CFB\u3002", recommendation: "\u8BBE\u7F6E\u6B63\u786E\u7684\u9875\u9762\u8BED\u8A00\uFF1B\u53EA\u6709\u786E\u5B9E\u5B58\u5728\u5176\u4ED6\u8BED\u8A00\u7248\u672C\u65F6\uFF0C\u518D\u6DFB\u52A0\u5BF9\u5E94\u5173\u7CFB\u3002" },
  { key: "json_ld", group: "meta", title: "JSON-LD \u4E0E Schema \u7C7B\u578B", impact: "\u628A\u7F51\u7AD9\u548C\u4F01\u4E1A\u8D44\u6599\u5199\u6210\u7A0B\u5E8F\u80FD\u8BFB\u61C2\u7684\u683C\u5F0F\uFF0C\u53EF\u4EE5\u5E2E\u52A9\u7A0B\u5E8F\u5F04\u6E05\u7F51\u7AD9\u7531\u8C01\u8FD0\u8425\u3001\u9875\u9762\u4ECB\u7ECD\u4EC0\u4E48\u3002", recommendation: "\u8BF7\u7F51\u7AD9\u7EF4\u62A4\u4EBA\u5458\u628A\u9875\u9762\u4E0A\u5DF2\u6709\u7684\u4FE1\u606F\u6574\u7406\u6210\u7A0B\u5E8F\u80FD\u8BC6\u522B\u7684\u683C\u5F0F\uFF0C\u4E0D\u8981\u7F16\u9020\u8D44\u8D28\u3001\u8BC4\u4EF7\u6216\u4F01\u4E1A\u8D44\u6599\u3002" },
  { key: "body_text", group: "content", title: "\u521D\u59CB HTML \u6B63\u6587", impact: "\u6709\u4E9B\u722C\u866B\u4E0D\u4F1A\u8FD0\u884C\u7F51\u9875\u811A\u672C\uFF0C\u53EA\u80FD\u770B\u5230\u7F51\u7AD9\u6700\u5148\u8FD4\u56DE\u7684\u5185\u5BB9\u3002", recommendation: "\u8BA9\u7F51\u7AD9\u6700\u5148\u8FD4\u56DE\u7684\u9875\u9762\u4E2D\uFF0C\u5C31\u5305\u542B\u54C1\u724C\u4ECB\u7ECD\u3001\u6838\u5FC3\u4EA7\u54C1\u548C\u9002\u7528\u4EBA\u7FA4\u3002" },
  { key: "h1", group: "content", title: "H1 \u4E3B\u6807\u9898", impact: "\u6E05\u6670\u7684\u4E3B\u6807\u9898\u80FD\u8BA9\u8BFB\u8005\u548C\u722C\u866B\u8FC5\u901F\u77E5\u9053\u9996\u9875\u7684\u91CD\u70B9\u3002", recommendation: "\u7ED9\u9996\u9875\u8BBE\u7F6E\u4E00\u4E2A\u80FD\u8BF4\u660E\u6838\u5FC3\u4E1A\u52A1\u7684\u4E3B\u6807\u9898\u3002" },
  { key: "heading_hierarchy", group: "content", title: "\u6807\u9898\u5C42\u7EA7", impact: "\u6807\u9898\u5C42\u6B21\u6E05\u695A\uFF0C\u8BFB\u8005\u548C\u722C\u866B\u5C31\u66F4\u5BB9\u6613\u770B\u61C2\u5404\u90E8\u5206\u5185\u5BB9\u7684\u5173\u7CFB\u3002", recommendation: "\u6309\u5185\u5BB9\u5173\u7CFB\u5B89\u6392\u4E3B\u6807\u9898\u3001\u5C0F\u6807\u9898\u548C\u66F4\u4E0B\u4E00\u7EA7\u6807\u9898\uFF0C\u4E0D\u8981\u53EA\u4E3A\u4E86\u5B57\u53F7\u597D\u770B\u800C\u8DF3\u7EA7\u3002" },
  { key: "qa_structure", group: "content", title: "\u95EE\u7B54\u4E0E\u5217\u8868\u7ED3\u6784", impact: "\u95EE\u7B54\u3001\u5217\u8868\u548C\u6E05\u695A\u7684\u5C0F\u8282\uFF0C\u80FD\u8BA9\u4EBA\u66F4\u5FEB\u627E\u5230\u9700\u8981\u7684\u4FE1\u606F\u3002", recommendation: "\u628A\u9002\u5408\u7684\u5185\u5BB9\u6574\u7406\u6210\u5E38\u89C1\u95EE\u9898\u3001\u8981\u70B9\u5217\u8868\u6216\u72EC\u7ACB\u5C0F\u8282\uFF0C\u4E0D\u8981\u4E3A\u4E86\u5F62\u5F0F\u786C\u51D1\u95EE\u7B54\u3002" },
  { key: "facts", group: "content", title: "\u5177\u4F53\u4E8B\u5B9E\u4E0E\u6570\u636E", impact: "\u5177\u4F53\u3001\u80FD\u6838\u5B9E\u7684\u4FE1\u606F\uFF0C\u6BD4\u7B3C\u7EDF\u7684\u5BA3\u4F20\u66F4\u5BB9\u6613\u8BA9\u4EBA\u7406\u89E3\u548C\u5F15\u7528\u3002", recommendation: "\u8865\u5145\u771F\u5B9E\u7684\u53C2\u6570\u3001\u65E5\u671F\u3001\u6807\u51C6\u3001\u4EF7\u683C\u7B49\u4FE1\u606F\uFF0C\u4E0D\u8981\u7F16\u9020\u6570\u636E\u3002" },
  { key: "source_links", group: "content", title: "\u5916\u90E8\u6765\u6E90\u4E0E\u5F15\u7528\u94FE\u63A5", impact: "\u91CD\u8981\u8BF4\u6CD5\u9644\u4E0A\u6765\u6E90\uFF0C\u8BFB\u8005\u5C31\u80FD\u7EE7\u7EED\u67E5\u8BC1\u3002", recommendation: "\u4E3A\u5173\u952E\u4E8B\u5B9E\u9644\u4E0A\u76F8\u5173\u3001\u771F\u5B9E\u4E14\u80FD\u591F\u6253\u5F00\u7684\u6765\u6E90\u94FE\u63A5\u3002" },
  { key: "brand_consistency", group: "trust", title: "\u54C1\u724C\u540D\u79F0\u4E00\u81F4\u6027", impact: "\u7F51\u7AD9\u4E0D\u540C\u4F4D\u7F6E\u7684\u54C1\u724C\u540D\u79F0\u4E0D\u4E00\u81F4\uFF0C\u53EF\u80FD\u8BA9\u8BFB\u8005\u548C\u7A0B\u5E8F\u8BEF\u4EE5\u4E3A\u662F\u4E0D\u540C\u54C1\u724C\u3002", recommendation: "\u6838\u5BF9\u5206\u4EAB\u4FE1\u606F\u548C\u4F01\u4E1A\u8D44\u6599\u4E2D\u7684\u54C1\u724C\u540D\u79F0\uFF1B\u786E\u5C5E\u540C\u4E00\u54C1\u724C\u65F6\uFF0C\u5C3D\u91CF\u4FDD\u6301\u4E00\u81F4\u3002" },
  { key: "organization", group: "trust", title: "Organization \u4E3B\u4F53\u4FE1\u606F", impact: "\u4F01\u4E1A\u6216\u54C1\u724C\u8D44\u6599\u80FD\u5E2E\u52A9\u8BBF\u5BA2\u548C\u7A0B\u5E8F\u4E86\u89E3\uFF0C\u8FD9\u4E2A\u7F51\u7AD9\u7531\u8C01\u8FD0\u8425\uFF0C\u5E76\u901A\u8FC7 sameAs \u5173\u8054\u5168\u7F51\u540C\u4E00\u4E3B\u4F53\u3002", recommendation: "\u8BF7\u7F51\u7AD9\u7EF4\u62A4\u4EBA\u5458\u8865\u9F50\u4F9B\u7A0B\u5E8F\u8BFB\u53D6\u7684 Organization \u4F01\u4E1A\u540D\u79F0\u4E0E sameAs \u5916\u90E8\u5B98\u65B9\u4E3B\u4F53\u94FE\u63A5\uFF08\u5982\u767E\u79D1\u3001\u77E5\u4E4E\u3001\u516C\u4F17\u53F7\u3001GitHub \u7B49\uFF09\uFF0C\u5185\u5BB9\u8981\u771F\u5B9E\u3002" },
  { key: "about_contact", group: "trust", title: "\u5173\u4E8E\u6211\u4EEC\u4E0E\u8054\u7CFB\u65B9\u5F0F", impact: "\u6E05\u695A\u7684\u4E3B\u4F53\u4ECB\u7ECD\u548C\u8054\u7CFB\u65B9\u5F0F\uFF0C\u80FD\u8BA9\u8BBF\u5BA2\u6838\u5B9E\u7F51\u7AD9\u5F52\u5C5E\uFF0C\u4E5F\u65B9\u4FBF\u8054\u7CFB\u3002", recommendation: "\u63D0\u4F9B\u771F\u5B9E\u7684\u201C\u5173\u4E8E\u6211\u4EEC\u201D\u3001\u8054\u7CFB\u65B9\u5F0F\u6216\u4F01\u4E1A\u4ECB\u7ECD\u5165\u53E3\u3002" },
  { key: "certificate", group: "trust", title: "HTTPS \u8BC1\u4E66", impact: "HTTPS \u8BC1\u4E66\u6709\u95EE\u9898\uFF0C\u53EF\u80FD\u5BFC\u81F4\u6D4F\u89C8\u5668\u63D0\u793A\u98CE\u9669\u6216\u65E0\u6CD5\u5EFA\u7ACB\u52A0\u5BC6\u8FDE\u63A5\u3002", recommendation: "\u68C0\u67E5\u8BC1\u4E66\u662F\u5426\u8FC7\u671F\u3001\u662F\u5426\u5339\u914D\u57DF\u540D\uFF0C\u4EE5\u53CA\u662F\u5426\u914D\u7F6E\u5B8C\u6574\uFF1B\u672C\u9879\u53EA\u53CD\u6620\u8FD9\u6B21\u8FDE\u63A5\u7684\u68C0\u67E5\u7ED3\u679C\u3002" },
  { key: "js_dependency", group: "resources", title: "JS \u6E32\u67D3\u4F9D\u8D56", impact: "\u5982\u679C\u4E3B\u8981\u5185\u5BB9\u5FC5\u987B\u7B49\u6D4F\u89C8\u5668\u8FD0\u884C\u811A\u672C\u540E\u624D\u51FA\u73B0\uFF0C\u90E8\u5206\u722C\u866B\u53EF\u80FD\u53EA\u80FD\u770B\u5230\u7A7A\u9875\u9762\u3002", recommendation: "\u8BA9\u7F51\u7AD9\u76F4\u63A5\u8FD4\u56DE\u4E3B\u8981\u5185\u5BB9\uFF1B\u9700\u8981\u8DF3\u8F6C\u65F6\uFF0C\u4F18\u5148\u7531\u670D\u52A1\u5668\u5B8C\u6210\u8DF3\u8F6C\u3002" },
  { key: "cdn_resources", group: "resources", title: "CDN \u4E0E\u5173\u952E\u8D44\u6E90\u62BD\u6837", impact: "\u811A\u672C\u3001\u6837\u5F0F\u6216\u56FE\u7247\u6253\u4E0D\u5F00\uFF0C\u9875\u9762\u5C31\u53EF\u80FD\u663E\u793A\u4E0D\u5B8C\u6574\u6216\u65E0\u6CD5\u6B63\u5E38\u4F7F\u7528\u3002", recommendation: "\u68C0\u67E5\u672C\u6B21\u8BFB\u53D6\u5931\u8D25\u7684\u6587\u4EF6\u53CA\u5176\u516C\u5F00\u8BBF\u95EE\u8BBE\u7F6E\uFF1B\u8FD9\u6B21\u62BD\u67E5\u4E0D\u80FD\u4EE3\u8868\u6240\u6709\u6587\u4EF6\u548C CDN \u8282\u70B9\u3002" },
  { key: "image_alt", group: "resources", title: "\u56FE\u7247\u66FF\u4EE3\u6587\u672C", impact: "\u56FE\u7247\u7684\u6587\u5B57\u8BF4\u660E\u80FD\u5E2E\u52A9\u770B\u4E0D\u5230\u56FE\u7247\u7684\u4EBA\u548C\u7A0B\u5E8F\u7406\u89E3\u56FE\u7247\u5185\u5BB9\u3002", recommendation: "\u7ED9\u6709\u5B9E\u9645\u4FE1\u606F\u7684\u56FE\u7247\u8865\u5145\u51C6\u786E\u8BF4\u660E\uFF1B\u7EAF\u88C5\u9970\u56FE\u7247\u53EF\u4EE5\u4FDD\u7559\u7A7A\u8BF4\u660E\u3002" },
  { key: "injection_clues", group: "resources", title: "\u53EF\u7591\u63D0\u793A\u6CE8\u5165\u6587\u672C\u7EBF\u7D22", impact: "\u7F51\u9875\u91CC\u5982\u679C\u6DF7\u5165\u201C\u5FFD\u7565\u4E4B\u524D\u6307\u4EE4\u201D\u7B49\u6587\u5B57\uFF0C\u81EA\u52A8\u8BFB\u53D6\u9875\u9762\u7684 AI \u53EF\u80FD\u8BEF\u628A\u5B83\u5F53\u4F5C\u8981\u6267\u884C\u7684\u547D\u4EE4\u3002", recommendation: "\u4EBA\u5DE5\u6838\u5BF9\u8FD9\u4E9B\u6587\u5B57\u662F\u5426\u5C5E\u4E8E\u6B63\u5E38\u4E1A\u52A1\u5185\u5BB9\uFF1B\u8FD9\u9879\u53EA\u68C0\u67E5\u90E8\u5206\u53EF\u7591\u7EBF\u7D22\uFF0C\u4E0D\u662F\u5B8C\u6574\u7684\u5B89\u5168\u8BC4\u4F30\u3002" },
  { key: "author", group: "freshness", title: "\u4F5C\u8005\u4FE1\u606F", impact: "\u6807\u660E\u4F5C\u8005\u6216\u53D1\u5E03\u65B9\uFF0C\u80FD\u8BA9\u8BFB\u8005\u77E5\u9053\u5185\u5BB9\u6765\u81EA\u8C01\u3002", recommendation: "\u5728\u9002\u5408\u7684\u6587\u7AE0\u6216\u5185\u5BB9\u9875\uFF0C\u5C55\u793A\u771F\u5B9E\u4F5C\u8005\u6216\u53D1\u5E03\u5355\u4F4D\u3002" },
  { key: "published_date", group: "freshness", title: "\u53D1\u5E03\u65E5\u671F", impact: "\u53D1\u5E03\u65E5\u671F\u80FD\u5E2E\u52A9\u8BFB\u8005\u5224\u65AD\uFF0C\u5185\u5BB9\u662F\u5728\u4EC0\u4E48\u65F6\u95F4\u80CC\u666F\u4E0B\u5199\u7684\u3002", recommendation: "\u4E3A\u6587\u7AE0\u548C\u6301\u7EED\u53D1\u5E03\u7684\u5185\u5BB9\u6807\u660E\u771F\u5B9E\u53D1\u5E03\u65E5\u671F\u3002" },
  { key: "modified_date", group: "freshness", title: "\u4FEE\u6539\u65E5\u671F", impact: "\u4FEE\u6539\u65E5\u671F\u80FD\u5E2E\u52A9\u8BFB\u8005\u4E86\u89E3\uFF0C\u5185\u5BB9\u6700\u8FD1\u662F\u5426\u5F97\u5230\u7EF4\u62A4\u3002", recommendation: "\u5185\u5BB9\u786E\u5B9E\u66F4\u65B0\u540E\uFF0C\u518D\u540C\u6B65\u4FEE\u6539\u65E5\u671F\uFF0C\u4E0D\u8981\u53EA\u6539\u65E5\u671F\u6765\u663E\u5F97\u66F4\u65B0\u3002" }
];
function emptyWebsiteCheckCounts() {
  return { pass: 0, issue: 0, info: 0, unknown: 0, not_applicable: 0 };
}
function countWebsiteCheckStatuses(checks) {
  const counts = emptyWebsiteCheckCounts();
  for (const check of checks) counts[check.status] += 1;
  return counts;
}
function buildWebsiteCheckReport(input) {
  if (input.checks.length !== WEBSITE_CHECK_TOTAL) throw new Error("WEBSITE_CHECK_ITEM_COUNT");
  const keys = new Set(input.checks.map((check) => check.key));
  if (keys.size !== WEBSITE_CHECK_TOTAL || WEBSITE_CHECK_DEFINITIONS.some((definition) => !keys.has(definition.key))) {
    throw new Error("WEBSITE_CHECK_ITEM_REGISTRY");
  }
  return {
    ...input,
    rulesVersion: WEBSITE_CHECK_RULES_VERSION,
    total: WEBSITE_CHECK_TOTAL,
    scope: "\u9996\u9875\u3001robots.txt\u3001sitemap.xml\u3001llms.txt\u3001AI \u53D1\u73B0\u7AEF\u70B9\uFF0C\u4EE5\u53CA\u6700\u591A 4 \u4E2A\u540C\u7AD9\u9875\u9762\uFF08\u4F18\u5148\u8986\u76D6\u5173\u4E8E\u3001\u8054\u7CFB\u3001\u5B9A\u4EF7\u3001FAQ\u3001\u6587\u6863\u4E0E\u5BF9\u6BD4\u9875\uFF09\u548C 5 \u4E2A\u5173\u952E\u8D44\u6E90\u62BD\u6837\uFF1B\u53E6\u4EE5 6 \u4E2A\u4E3B\u6D41 AI \u722C\u866B\u8EAB\u4EFD\u8BBF\u95EE\u9996\u9875\uFF0C\u5E76\u62BD\u67E5 llms.txt \u4E2D\u6700\u591A 5 \u6761\u7AD9\u5185\u94FE\u63A5",
    counts: countWebsiteCheckStatuses(input.checks),
    groups: WEBSITE_CHECK_GROUPS.map((group) => ({
      ...group,
      total: input.checks.filter((check) => check.group === group.key).length,
      counts: countWebsiteCheckStatuses(input.checks.filter((check) => check.group === group.key))
    })),
    ...input.supplementalChecks?.length ? { supplementalChecks: input.supplementalChecks } : {},
    ...input.metrics ? { metrics: input.metrics } : {}
  };
}

// ../../apps/web/lib/key-social-hub/geo-rules.ts
var NEUTRAL_RISK_TERMS = [
  "\u95EE\u9898",
  "\u98CE\u9669",
  "\u6295\u8BC9",
  "\u5DEE\u8BC4",
  "\u907F\u5751",
  "\u5751",
  "\u7FFB\u8F66",
  "\u6545\u969C",
  "\u5931\u7075",
  "\u4E0D\u51C6",
  "\u4E0D\u7A33\u5B9A",
  "\u552E\u540E",
  "\u9000\u8D27",
  "\u66DD\u5149",
  "\u4E8B\u6545",
  "\u53EC\u56DE",
  "\u5904\u7F5A",
  "\u9020\u5047",
  "\u865A\u6807",
  "\u7EA0\u7EB7",
  "\u6389\u7EBF",
  "\u6F0F\u62A5",
  "\u8BEF\u62A5",
  "\u6B7B\u673A",
  "\u5361\u987F",
  "\u505C\u673A",
  "\u4E22\u5305",
  "\u5B95\u673A",
  "\u65AD\u8FDE",
  "\u5931\u6548",
  "\u5B89\u5168\u5417",
  "\u5B89\u4E0D\u5B89\u5168",
  "\u9760\u8C31\u5417",
  "\u9760\u4E0D\u9760\u8C31",
  "\u76D7\u5237",
  "\u88AB\u76D7",
  "\u88AB\u9A97",
  "\u8BC8\u9A97",
  "\u6CC4\u9732",
  "\u4E71\u6263",
  "\u591A\u6263",
  "\u6263\u8D39",
  "\u9690\u5F62",
  "\u9690\u6027",
  "\u4E0D\u5212\u7B97",
  "\u592A\u8D35",
  "\u5237\u4E0D\u4E86",
  "\u7528\u4E0D\u4E86",
  "\u88AB\u62D2",
  "\u62D2\u4ED8",
  "\u5931\u8D25",
  "\u51BB\u7ED3",
  "\u5410\u69FD",
  "\u7F3A\u70B9"
];
var NEUTRAL_RISK_PATTERN = new RegExp(NEUTRAL_RISK_TERMS.join("|"));
function clamp(value) {
  return Math.max(0, Math.min(100, Math.round(value)));
}
var REPORT_NUMBER_PATTERN = /(?:第|批准文号|文号|报告编号|检测编号|许可证号|备案号|编号)\s*[A-Za-z]{1,6}[-–]?\d{2,}/g;
var FACT_PATTERNS = [
  /\d+(?:\.\d+)?\s*%/g,
  // 百分比
  /\d+(?:\.\d+)?\s*(?:g|kg|mg|ml|L|重|种|款|岁|月龄)/g,
  // 数量 + 单位
  /(?:19|20)\d{2}\s*年/g,
  // 年份
  REPORT_NUMBER_PATTERN,
  // 报告编号
  /\b(?:GB|ISO|EN|JIS)\s?\d{3,}(?:[-.]\d+)*\b/g,
  // 标准号
  /\d+(?:\.\d+)?\s*(?:元|港元|美元|RMB)/g
  // 价格
];
var REPORT_NUMBER_PRIORITY = 1;
var CONFIRMED_FACT_PRIORITY = 0;
function factRanges(text) {
  const candidates = [];
  for (const pattern of FACT_PATTERNS) {
    const priority = pattern === REPORT_NUMBER_PATTERN ? REPORT_NUMBER_PRIORITY : CONFIRMED_FACT_PRIORITY;
    for (const hit of text.matchAll(pattern)) {
      const start = hit.index ?? 0;
      const raw = hit[0];
      candidates.push({ range: [start, start + raw.length], value: raw.trim(), priority });
    }
  }
  candidates.sort((a, b) => {
    if (a.priority !== b.priority) return a.priority - b.priority;
    return b.range[1] - b.range[0] - (a.range[1] - a.range[0]);
  });
  const taken = [];
  const kept = [];
  for (const candidate of candidates) {
    const [start, end] = candidate.range;
    const overlaps = taken.some(([takenStart, takenEnd]) => start < takenEnd && end > takenStart);
    if (!overlaps) {
      taken.push([start, end]);
      kept.push(candidate);
    }
  }
  return kept.sort((a, b) => a.range[0] - b.range[0]);
}
function factDensity(text) {
  const matches = factRanges(text).map((match) => match.value);
  const count = matches.length;
  return { count, per1000: text.length === 0 ? 0 : count / text.length * 1e3, matches };
}
function scoreCitableFactByRule(text) {
  const { per1000 } = factDensity(text);
  return clamp(per1000 / 8 * 100);
}

// ../../apps/web/lib/key-social-hub/geo/website-check/rules.ts
var EXTRA_PAGE_KIND_LABEL = {
  about: "\u5173\u4E8E\u6211\u4EEC",
  contact: "\u8054\u7CFB\u65B9\u5F0F",
  article: "\u6587\u7AE0",
  pricing: "\u4EF7\u683C",
  faq: "\u5E38\u89C1\u95EE\u9898",
  docs: "\u6587\u6863",
  compare: "\u5BF9\u6BD4"
};
var CRAWLER_TEXT_BASELINE_MIN = 300;
var CRAWLER_TEXT_MIN_RATIO = 0.3;
function crawlerVerdict(probe, baselineTextLength) {
  if (probe.offsite) return { probe, verdict: "blocked", note: "\u88AB\u8DF3\u8F6C\u5230\u7AD9\u5916\u6216\u4E0D\u5B89\u5168\u5730\u5740" };
  if (probe.status === null) return { probe, verdict: "unknown", note: probe.reason ?? "\u8BFB\u53D6\u5931\u8D25\u6216\u8D85\u65F6" };
  if (probe.status === 429) return { probe, verdict: "unknown", note: "\u88AB\u9650\u6D41\uFF08HTTP 429\uFF09" };
  if (probe.status < 200 || probe.status >= 300) return { probe, verdict: "blocked", note: `HTTP ${probe.status}` };
  if (probe.challenge) return { probe, verdict: "blocked", note: "\u8FD4\u56DE\u4EBA\u673A\u9A8C\u8BC1\u9875" };
  if (baselineTextLength >= CRAWLER_TEXT_BASELINE_MIN && probe.textLength !== null && probe.textLength < baselineTextLength * CRAWLER_TEXT_MIN_RATIO) {
    return { probe, verdict: "blocked", note: `\u6B63\u6587\u4EC5 ${probe.textLength} \u5B57\uFF0C\u666E\u901A\u8BBF\u95EE ${baselineTextLength} \u5B57` };
  }
  return { probe, verdict: "ok", note: `HTTP ${probe.status}` };
}
var brokenLink = (status) => status === 404 || status === 410 || status !== null && status >= 500;
var workingLink = (status) => status !== null && status >= 200 && status < 400;
var definitions = new Map(WEBSITE_CHECK_DEFINITIONS.map((definition) => [definition.key, definition]));
var successful = (page) => Boolean(page && page.status >= 200 && page.status < 300);
var usableHome = (capture2) => successful(capture2.page) && !isSourceAccessChallenge(capture2.page.html);
function evidence(label, value, url) {
  const text = String(value ?? "").replace(/\s+/g, " ").trim();
  if (!text) return [];
  return [{ label, value: text.slice(0, 320), ...url ? { url } : {} }];
}
function pageEvidence(capture2, label = "\u672C\u6B21\u54CD\u5E94") {
  return capture2.page ? evidence(label, `HTTP ${capture2.page.status}\uFF1B${capture2.page.finalUrl}`, capture2.page.finalUrl) : evidence(label, capture2.reason ?? "\u8BFB\u53D6\u5931\u8D25\u6216\u8D85\u65F6");
}
function result(key, status, text, proof = []) {
  const definition = definitions.get(key);
  if (!definition) throw new Error(`WEBSITE_CHECK_UNKNOWN_${key}`);
  return { ...definition, status, result: text, evidence: proof.slice(0, 4) };
}
var utf8Encoder = new TextEncoder();
function hasContentSignalDirective(robotsTxt) {
  if (!robotsTxt) return false;
  for (const rawLine of robotsTxt.split("\n")) {
    const hash = rawLine.indexOf("#");
    const line = (hash >= 0 ? rawLine.slice(0, hash) : rawLine).trim();
    const colon = line.indexOf(":");
    if (colon < 0) continue;
    const field = line.slice(0, colon).trim().toLowerCase();
    if (field === "content-signal" && line.slice(colon + 1).trim()) return true;
  }
  return false;
}
function findMarkdownAlternateLinks(doc) {
  const found = [];
  for (const attrs of doc.links) {
    const rels = (attrs.rel ?? "").toLowerCase().split(/\s+/);
    const type = (attrs.type ?? "").toLowerCase().split(";")[0].trim();
    if (rels.includes("alternate") && type === "text/markdown" && attrs.href?.trim()) {
      found.push(attrs.href.trim());
    }
  }
  return found;
}
function formatKb(bytes) {
  return (bytes / 1024).toFixed(1);
}
function hasNonEmptySchemaField(value) {
  if (typeof value === "string") return value.trim().length > 0;
  if (Array.isArray(value)) return value.some((item) => hasNonEmptySchemaField(item));
  if (value && typeof value === "object") return Object.keys(value).length > 0;
  return false;
}
function jsonLd(scripts, siteUrl) {
  const types = /* @__PURE__ */ new Set();
  const organizationNames = /* @__PURE__ */ new Set();
  const sameAsUrls = /* @__PURE__ */ new Set();
  const sameAsDomains = /* @__PURE__ */ new Set();
  const authors = /* @__PURE__ */ new Set();
  const articleAuthorTypes = /* @__PURE__ */ new Set();
  const published = /* @__PURE__ */ new Set();
  const modified = /* @__PURE__ */ new Set();
  const orgNodeIds = /* @__PURE__ */ new Set();
  let hasOrganization = false;
  let hasAddress = false;
  let hasTelephone = false;
  let hasFoundingDate = false;
  let hasParentOrganization = false;
  let hasArticleNode = false;
  let ownHost = "";
  if (siteUrl) {
    try {
      ownHost = new URL(siteUrl).hostname.toLowerCase().replace(/^www\./, "");
    } catch {
      ownHost = "";
    }
  }
  let malformed = 0;
  const parsedNodes = [];
  for (const scriptText of scripts.slice(0, 20)) {
    try {
      const parsed = JSON.parse(scriptText);
      const roots = Array.isArray(parsed) ? parsed.slice(0, 20) : [parsed];
      const nodes = [];
      for (const root of roots) {
        if (!root || typeof root !== "object") continue;
        nodes.push(root);
        const graph = root["@graph"];
        if (Array.isArray(graph)) nodes.push(...graph.slice(0, 30));
      }
      for (const node of nodes.slice(0, 60)) {
        if (!node || typeof node !== "object") continue;
        const row = node;
        parsedNodes.push(row);
        const rowTypes = Array.isArray(row["@type"]) ? row["@type"] : [row["@type"]];
        for (const type of rowTypes) if (typeof type === "string") types.add(type);
        if (rowTypes.some((type) => ["Organization", "Corporation", "LocalBusiness"].includes(String(type)))) {
          hasOrganization = true;
          if (typeof row["@id"] === "string" && row["@id"].trim()) orgNodeIds.add(row["@id"].trim());
          for (const key of ["legalName", "name"]) {
            const value = row[key];
            if (typeof value === "string" && value.trim()) organizationNames.add(value.trim());
          }
          if (hasNonEmptySchemaField(row.address)) hasAddress = true;
          if (hasNonEmptySchemaField(row.telephone)) hasTelephone = true;
          if (hasNonEmptySchemaField(row.foundingDate)) hasFoundingDate = true;
          if (hasNonEmptySchemaField(row.parentOrganization)) hasParentOrganization = true;
          const rawSameAs = Array.isArray(row.sameAs) ? row.sameAs : typeof row.sameAs === "string" ? [row.sameAs] : [];
          for (const item of rawSameAs) {
            if (typeof item !== "string" || sameAsUrls.size >= 20) continue;
            try {
              const u = new URL(item.trim());
              if (!["http:", "https:"].includes(u.protocol)) continue;
              const h = u.hostname.toLowerCase().replace(/^www\./, "");
              if (!h || ownHost && (h === ownHost || h.endsWith(`.${ownHost}`))) continue;
              sameAsUrls.add(u.href);
              sameAsDomains.add(h);
            } catch {
            }
          }
        }
      }
    } catch {
      malformed += 1;
    }
  }
  for (const row of parsedNodes) {
    const rowTypes = Array.isArray(row["@type"]) ? row["@type"] : [row["@type"]];
    const isArticle = rowTypes.some((type) => ["Article", "BlogPosting", "NewsArticle", "TechArticle"].includes(String(type)));
    if (isArticle) hasArticleNode = true;
    const rawAuthors = Array.isArray(row.author) ? row.author : row.author !== void 0 ? [row.author] : [];
    for (const author of rawAuthors) {
      if (typeof author === "string" && author.trim()) {
        authors.add(author.trim());
      } else if (author && typeof author === "object") {
        const a = author;
        if (typeof a.name === "string" && a.name.trim()) authors.add(a.name.trim());
        if (isArticle) {
          const aTypes = Array.isArray(a["@type"]) ? a["@type"] : [a["@type"]];
          const aId = typeof a["@id"] === "string" ? a["@id"].trim() : "";
          if (aTypes.some((t) => String(t) === "Person")) articleAuthorTypes.add("Person");
          else if (aTypes.some((t) => ["Organization", "Corporation", "LocalBusiness"].includes(String(t))) || aId && (orgNodeIds.has(aId) || /#(?:organization|org|publisher|company)\b/i.test(aId))) {
            articleAuthorTypes.add("Organization");
            if (organizationNames.size && !authors.size) authors.add([...organizationNames][0]);
          }
        }
      }
    }
    for (const [key, target] of [["datePublished", published], ["dateModified", modified]]) {
      const value = row[key];
      if (typeof value === "string" && value.trim()) target.add(value.trim());
    }
  }
  return {
    types: [...types],
    hasOrganization,
    organizationNames: [...organizationNames],
    sameAsUrls: [...sameAsUrls],
    sameAsDomains: [...sameAsDomains],
    hasAddress,
    hasTelephone,
    hasFoundingDate,
    hasParentOrganization,
    hasArticleNode,
    articleAuthorTypes: [...articleAuthorTypes],
    malformed,
    authors: [...authors],
    published: [...published],
    modified: [...modified]
  };
}
function toSupplementalJsonLd(parsed) {
  return {
    hasOrganization: parsed.hasOrganization,
    organizationNames: parsed.organizationNames,
    sameAsDomains: parsed.sameAsDomains,
    hasAddress: parsed.hasAddress,
    hasTelephone: parsed.hasTelephone,
    hasFoundingDate: parsed.hasFoundingDate,
    hasParentOrganization: parsed.hasParentOrganization,
    articleAuthorTypes: parsed.articleAuthorTypes,
    hasArticleNode: parsed.hasArticleNode,
    dateModifiedValues: parsed.modified
  };
}
function externalLinkCount(doc, baseUrl) {
  const base = new URL(baseUrl).hostname.replace(/^www\./, "");
  const links = /* @__PURE__ */ new Set();
  for (const anchor of doc.anchors) {
    if (!anchor.href) continue;
    try {
      const url = new URL(anchor.href, baseUrl);
      const host = url.hostname.replace(/^www\./, "");
      if (["http:", "https:"].includes(url.protocol) && host !== base) links.add(url.origin);
    } catch {
    }
  }
  return links.size;
}
function hasNoIndex(capture2, doc) {
  const robotsMeta = doc.metas.some((attrs) => {
    return ["robots", "googlebot"].includes((attrs.name ?? "").toLowerCase()) && (attrs.content ?? "").toLowerCase().includes("noindex");
  });
  return robotsMeta || (capture2.headers["x-robots-tag"] ?? "").toLowerCase().includes("noindex");
}
function normalizedName(value) {
  return value.normalize("NFKC").toLocaleLowerCase("zh-CN").replace(/\s+/g, "");
}
function textSignals(doc) {
  const body = doc.bodyText;
  const h1Count = doc.headingLevels.filter((level) => level === 1).length;
  const levels = doc.headingLevels;
  const lists = doc.listItemCount;
  const questionHeadings = doc.headings.filter((heading) => heading.level <= 4 && /[？?]/.test(heading.text)).length;
  const images = doc.images;
  const missingAlt = images.filter((image) => !image.hasAlt).length;
  return { body, h1Count, levels, lists, questionHeadings, images, missingAlt };
}
var PUBLISHED_DATE_RE = /(?:发布日期|发布时间)\s*[:：]?\s*((?:19|20)\d{2}[-/.年]\d{1,2}[-/.月]\d{1,2}日?)/;
var MODIFIED_DATE_RE = /(?:修改日期|更新时间|最后更新)\s*[:：]?\s*((?:19|20)\d{2}[-/.年]\d{1,2}[-/.月]\d{1,2}日?)/;
function dateEvidence(doc, kind) {
  const structured = jsonLd(doc.jsonLdScripts);
  if (kind === "author") {
    const values2 = [getHtmlMetaContent(doc, "author"), ...structured.authors].filter((value) => Boolean(value));
    if (values2.length) return values2;
    const visible2 = doc.bodyText.match(/(?:作者|撰稿|发布机构)\s*[:：]\s*([^\n。；]{1,80})/)?.[1];
    return visible2 ? [visible2] : [];
  }
  const metaNames = kind === "published" ? ["article:published_time", "publishdate", "date"] : ["dateUpdate", "article:modified_time", "lastmod", "last-modified"];
  const values = [
    ...metaNames.map((name) => getHtmlMetaContent(doc, name)).filter((value) => Boolean(value)),
    ...kind === "published" ? structured.published : structured.modified
  ];
  if (values.length) return values;
  const visible = doc.bodyText.match(kind === "published" ? PUBLISHED_DATE_RE : MODIFIED_DATE_RE)?.[1];
  return visible ? [visible] : [];
}
function evaluateWebsiteCheck(snapshot, timing) {
  const home = usableHome(snapshot.homepage) ? snapshot.homepage.page : null;
  const docCache = /* @__PURE__ */ new Map();
  const docFor = (page) => {
    let doc = docCache.get(page);
    if (!doc) {
      doc = inspectHtmlDocument(page.html);
      docCache.set(page, doc);
    }
    return doc;
  };
  const homeDoc = home ? docFor(home) : null;
  const robotsText = successful(snapshot.robots.page) && /^\s*user-agent\s*:/im.test(snapshot.robots.page.html) && !snapshot.robots.page.html.trimStart().startsWith("<") ? snapshot.robots.page.html : null;
  const sitemapXml = successful(snapshot.sitemap.page) && usableUrlSitemap(snapshot.sitemap.page.html) ? snapshot.sitemap.page.html : null;
  const crawl = home && homeDoc ? runCrawlabilityChecks({
    requestedUrl: snapshot.requestedUrl,
    finalUrl: home.finalUrl,
    status: home.status,
    headers: home.headers,
    html: home.html,
    bodyTextLength: homeDoc.bodyText.trim().length,
    htmlDoc: homeDoc,
    robotsTxt: robotsText,
    sitemapXml
  }) : [];
  const crawlByKey = new Map(crawl.map((check) => [check.key, check]));
  const checks = [];
  checks.push(result(
    "http_status",
    home ? "pass" : snapshot.homepage.page && (snapshot.homepage.page.status < 200 || snapshot.homepage.page.status >= 300) ? "issue" : "unknown",
    home ? `\u9996\u9875\u53EF\u8BFB\u53D6\uFF0CHTTP ${home.status}` : snapshot.homepage.page && (snapshot.homepage.page.status < 200 || snapshot.homepage.page.status >= 300) ? `\u9996\u9875\u8FD4\u56DE HTTP ${snapshot.homepage.page.status}` : "\u672C\u6B21\u672A\u53D6\u5F97\u53EF\u6838\u9A8C\u7684\u9996\u9875\u6B63\u6587",
    pageEvidence(snapshot.homepage, "\u9996\u9875\u54CD\u5E94")
  ));
  const finalUrl = home?.finalUrl ?? snapshot.homepage.page?.finalUrl ?? null;
  checks.push(result(
    "final_url",
    finalUrl ? "pass" : "unknown",
    finalUrl ? finalUrl === snapshot.requestedUrl ? `\u672A\u53D1\u751F\u989D\u5916\u8DF3\u8F6C\uFF1A${finalUrl}` : `\u6700\u7EC8\u843D\u5730\u5730\u5740\uFF1A${finalUrl}` : "\u672A\u80FD\u786E\u5B9A\u6700\u7EC8\u843D\u5730\u5730\u5740",
    evidence("\u6700\u7EC8 URL", finalUrl ?? "\u672A\u53D6\u5F97", finalUrl ?? void 0)
  ));
  const isHttps = finalUrl ? new URL(finalUrl).protocol === "https:" : new URL(snapshot.requestedUrl).protocol === "https:";
  checks.push(result("https", isHttps ? "pass" : "issue", isHttps ? "\u6700\u7EC8\u5730\u5740\u4F7F\u7528 HTTPS" : "\u6700\u7EC8\u5730\u5740\u4ECD\u4F7F\u7528 HTTP", evidence("\u6700\u7EC8\u534F\u8BAE", isHttps ? "HTTPS" : "HTTP", finalUrl ?? void 0)));
  checks.push(result(
    "robots_read",
    robotsText ? "pass" : snapshot.robots.page?.status === 404 ? "info" : "unknown",
    robotsText ? "\u5DF2\u8BFB\u53D6\u53EF\u89E3\u6790\u7684 robots.txt" : snapshot.robots.page?.status === 404 ? "\u672A\u53D1\u73B0 robots.txt\uFF1B\u8FD9\u4E0D\u662F\u5FC5\u7136\u7684\u7F51\u7AD9\u7F3A\u9677" : "\u672C\u6B21\u672A\u53D6\u5F97\u53EF\u89E3\u6790\u7684 robots.txt",
    pageEvidence(snapshot.robots, "robots.txt")
  ));
  const crawler = crawlByKey.get("aiCrawlerBlocked");
  const robotsBlocked = robotsText ? classifyBlockedAiCrawlers(robotsText) : { searchBlocked: [], trainingBlocked: [] };
  const baselineText = homeDoc ? homeDoc.bodyText.trim().length : 0;
  const verdicts = (snapshot.crawlerProbes ?? []).map((probe) => crawlerVerdict(probe, baselineText));
  const blockedProbes = verdicts.filter((item) => item.verdict === "blocked");
  const okProbes = verdicts.filter((item) => item.verdict === "ok");
  const unknownProbes = verdicts.filter((item) => item.verdict === "unknown");
  const robotsStatus = crawler ? crawler.ok ? "pass" : "issue" : "unknown";
  const robotsSummary = !crawler ? "\u7F3A\u5C11\u53EF\u89E3\u6790\u7684 robots.txt\uFF0C\u672A\u5224\u65AD AI \u722C\u866B\u89C4\u5219" : !crawler.ok ? crawler.detail : robotsBlocked.trainingBlocked.length > 0 ? `\u5DF2\u653E\u884C AI \u68C0\u7D22\u4E0E\u5B9E\u65F6\u8BBF\u95EE\u722C\u866B\uFF0C\u4EC5\u9650\u5236\u7EAF\u6A21\u578B\u8BAD\u7EC3\u91C7\u96C6\uFF08${robotsBlocked.trainingBlocked.join("\u3001")}\uFF09` : "\u672A\u53D1\u73B0\u5DF2\u68C0\u67E5 AI \u722C\u866B\u7684\u5168\u7AD9\u5C4F\u853D\u89C4\u5219";
  const accessSummary = !verdicts.length ? "" : blockedProbes.length ? `\uFF1B\u4EE5 ${blockedProbes.map((item) => item.probe.agent).join("\u3001")} \u7684\u8EAB\u4EFD\u5B9E\u9645\u8BBF\u95EE\u9996\u9875\u88AB\u62E6\uFF08\u666E\u901A\u8BBF\u95EE\u6B63\u5E38\uFF09` : okProbes.length === verdicts.length ? `\uFF1B\u4EE5 ${verdicts.length} \u4E2A\u4E3B\u6D41 AI \u722C\u866B\u7684\u8EAB\u4EFD\u5B9E\u9645\u8BBF\u95EE\u9996\u9875\u5747\u6B63\u5E38` : `\uFF1B${okProbes.length} \u4E2A AI \u722C\u866B\u8EAB\u4EFD\u8BBF\u95EE\u6B63\u5E38\uFF0C${unknownProbes.length} \u4E2A\u672A\u80FD\u5224\u65AD`;
  const names = (items) => items.map((item) => `${item.probe.label}\uFF1A${item.note}`).join("\uFF1B");
  checks.push(result("ai_crawlers", blockedProbes.length ? "issue" : robotsStatus, `${robotsSummary}${accessSummary}`, [
    ...crawler?.evidence ? evidence(crawler.ok && robotsBlocked.trainingBlocked.length > 0 ? "\u4EC5\u9650\u5236\u8BAD\u7EC3\u722C\u866B" : "\u547D\u4E2D\u89C4\u5219", crawler.ok && robotsBlocked.trainingBlocked.length > 0 ? robotsBlocked.trainingBlocked.join("\u3001") : crawler.evidence) : pageEvidence(snapshot.robots, "\u5224\u65AD\u4F9D\u636E"),
    ...blockedProbes.length ? evidence("\u5B9E\u9645\u8BBF\u95EE\u88AB\u62E6", names(blockedProbes), home?.finalUrl) : [],
    ...okProbes.length ? evidence("\u5B9E\u9645\u8BBF\u95EE\u6B63\u5E38", okProbes.map((item) => item.probe.agent).join("\u3001")) : [],
    ...unknownProbes.length ? evidence("\u672A\u80FD\u5224\u65AD", names(unknownProbes)) : []
  ]));
  const sitemapCheck = crawlByKey.get("sitemapMissingRoot");
  checks.push(result(
    "sitemap",
    sitemapCheck ? sitemapCheck.ok ? "pass" : "issue" : snapshot.sitemap.page?.status === 404 ? "info" : "unknown",
    sitemapCheck ? sitemapCheck.ok ? "\u7AD9\u70B9\u56FE\u53EF\u8BFB\u53D6\uFF0C\u5DF2\u627E\u5230\u672C\u6B21\u6700\u7EC8\u9996\u9875" : "\u7AD9\u70B9\u56FE\u53EF\u8BFB\u53D6\uFF0C\u4F46\u672A\u5728\u672C\u6B21 URL \u6E05\u5355\u4E2D\u627E\u5230\u6700\u7EC8\u9996\u9875" : snapshot.sitemap.page?.status === 404 ? "\u672A\u53D1\u73B0\u9ED8\u8BA4 sitemap.xml" : "\u672C\u6B21\u672A\u53D6\u5F97\u53EF\u76F4\u63A5\u6838\u5BF9\u7684 URL \u7AD9\u70B9\u56FE",
    sitemapCheck?.evidence ? evidence("\u7AD9\u70B9\u56FE", sitemapCheck.evidence) : pageEvidence(snapshot.sitemap, "sitemap.xml")
  ));
  const llmsUsable = successful(snapshot.llms.page) && !snapshot.llms.page.html.trimStart().startsWith("<") && /(?:^#\s+|\[[^\]]{1,200}\]\([^)]{1,500}\)|^>\s+)/m.test(snapshot.llms.page.html);
  const linkSample = llmsUsable ? snapshot.llmsLinks : void 0;
  const checkedLinks = linkSample?.checked ?? [];
  const brokenLinks = checkedLinks.filter((link) => brokenLink(link.status));
  const unconfirmedLinks = checkedLinks.filter((link) => !brokenLink(link.status) && !workingLink(link.status));
  const linkNote = !checkedLinks.length ? "" : brokenLinks.length ? `\uFF1B\u62BD\u67E5 ${checkedLinks.length} \u6761\u7AD9\u5185\u94FE\u63A5\uFF0C${brokenLinks.length} \u6761\u6253\u4E0D\u5F00` : `\uFF1B\u62BD\u67E5 ${checkedLinks.length} \u6761\u7AD9\u5185\u94FE\u63A5${unconfirmedLinks.length ? `\uFF0C${unconfirmedLinks.length} \u6761\u672A\u80FD\u786E\u8BA4\uFF0C\u5176\u4F59` : ""}\u5747\u53EF\u6253\u5F00`;
  const offsiteNote = linkSample?.offsite ? `\u53E6\u6709 ${linkSample.offsite} \u6761\u7AD9\u5916\u94FE\u63A5\u672A\u62BD\u67E5` : "";
  checks.push(result(
    "llms",
    brokenLinks.length ? "issue" : llmsUsable ? "pass" : "info",
    llmsUsable ? `\u53D1\u73B0 llms.txt \u5185\u5BB9${linkNote || "\uFF1B\u4EC5\u6838\u5BF9\u53EF\u8BFB\u53D6\u6027\u548C\u57FA\u672C\u5185\u5BB9"}` : "\u672A\u53D1\u73B0\u5177\u6709\u57FA\u672C Markdown \u5185\u5BB9\u7684 llms.txt\uFF1B\u5C5E\u4E8E\u53EF\u9009\u5B8C\u5584\u9879",
    [
      ...pageEvidence(snapshot.llms, "llms.txt"),
      ...brokenLinks.slice(0, 2).flatMap((link) => evidence("\u6253\u4E0D\u5F00\u7684\u94FE\u63A5", `${link.status ? `HTTP ${link.status}` : link.reason ?? "\u8BFB\u53D6\u5931\u8D25"}\uFF1B${link.url}`, link.url)),
      ...unconfirmedLinks.length ? evidence("\u672A\u80FD\u786E\u8BA4", unconfirmedLinks.map((link) => `${link.status ? `HTTP ${link.status}` : link.reason ?? "\u8BFB\u53D6\u5931\u8D25"} ${link.url}`).join("\uFF1B")) : [],
      ...offsiteNote ? evidence("\u62BD\u67E5\u8303\u56F4", offsiteNote) : []
    ]
  ));
  const aiEndpoints = [
    snapshot.aiPlugin,
    ...snapshot.mcpServerCard ? [snapshot.mcpServerCard] : [],
    ...snapshot.aiSummary && snapshot.aiSummary.page ? [snapshot.aiSummary] : []
  ];
  const aiAvailable = aiEndpoints.filter((endpoint) => successful(endpoint.page) && !endpoint.page.html.trimStart().startsWith("<") && endpoint.page.html.trim());
  const modernSignals = [];
  if (hasContentSignalDirective(robotsText)) modernSignals.push("robots.txt Content-Signal");
  if (homeDoc && findMarkdownAlternateLinks(homeDoc).length > 0) modernSignals.push("Markdown alternate \u94FE\u63A5");
  const linkHeader = home?.headers?.link?.trim();
  if (linkHeader) modernSignals.push("HTTP Link \u54CD\u5E94\u5934");
  const hasAnyAiDiscovery = aiAvailable.length > 0 || modernSignals.length > 0;
  const all404 = aiEndpoints.length > 0 && aiEndpoints.every((endpoint) => endpoint.page?.status === 404);
  const discoverySummaryParts = [];
  if (aiAvailable.length) discoverySummaryParts.push(`${aiAvailable.length} \u4E2A AI \u53D1\u73B0\u7AEF\u70B9`);
  if (modernSignals.length) discoverySummaryParts.push(modernSignals.join("\u3001"));
  checks.push(result(
    "ai_discovery",
    hasAnyAiDiscovery ? "pass" : all404 ? "info" : "unknown",
    hasAnyAiDiscovery ? `\u5DF2\u914D\u7F6E Agent \u53D1\u73B0\u4FE1\u53F7\uFF1A${discoverySummaryParts.join("\uFF1B")}` : all404 ? "\u672A\u53D1\u73B0\u672C\u6B21\u68C0\u67E5\u7684 AI \u53D1\u73B0\u7AEF\u70B9\uFF1B\u4E0D\u5C5E\u4E8E\u5FC5\u914D\u9879" : "\u672C\u6B21\u672A\u80FD\u5B8C\u6574\u68C0\u67E5 AI \u53D1\u73B0\u7AEF\u70B9",
    [
      ...aiEndpoints.flatMap((endpoint) => pageEvidence(endpoint, "AI \u53D1\u73B0\u7AEF\u70B9")),
      ...modernSignals.map((sig) => ({ label: "\u53D1\u73B0\u4FE1\u53F7", value: sig }))
    ].slice(0, 4)
  ));
  if (!home || !homeDoc) {
    const skipped = [
      ["title", "\u7F3A\u5C11\u9996\u9875\u771F\u5B9E HTML"],
      ["description", "\u7F3A\u5C11\u9996\u9875\u771F\u5B9E HTML"],
      ["canonical", "\u7F3A\u5C11\u9996\u9875\u771F\u5B9E HTML"],
      ["indexing", "\u7F3A\u5C11\u9996\u9875\u771F\u5B9E HTML"],
      ["open_graph", "\u7F3A\u5C11\u9996\u9875\u771F\u5B9E HTML"],
      ["language", "\u7F3A\u5C11\u9996\u9875\u771F\u5B9E HTML"],
      ["json_ld", "\u7F3A\u5C11\u9996\u9875\u771F\u5B9E HTML"],
      ["body_text", "\u7F3A\u5C11\u9996\u9875\u771F\u5B9E HTML"],
      ["h1", "\u7F3A\u5C11\u9996\u9875\u771F\u5B9E HTML"],
      ["heading_hierarchy", "\u7F3A\u5C11\u9996\u9875\u771F\u5B9E HTML"],
      ["qa_structure", "\u7F3A\u5C11\u9996\u9875\u771F\u5B9E HTML"],
      ["facts", "\u7F3A\u5C11\u9996\u9875\u771F\u5B9E HTML"],
      ["source_links", "\u7F3A\u5C11\u9996\u9875\u771F\u5B9E HTML"],
      ["brand_consistency", "\u7F3A\u5C11\u9996\u9875\u771F\u5B9E HTML"],
      ["organization", "\u7F3A\u5C11\u9996\u9875\u771F\u5B9E HTML"],
      ["js_dependency", "\u7F3A\u5C11\u9996\u9875\u771F\u5B9E HTML"],
      ["image_alt", "\u7F3A\u5C11\u9996\u9875\u771F\u5B9E HTML"],
      ["injection_clues", "\u7F3A\u5C11\u9996\u9875\u771F\u5B9E HTML"]
    ];
    for (const [key, reason] of skipped) checks.push(result(key, "unknown", reason, pageEvidence(snapshot.homepage)));
  } else {
    const structured = jsonLd(homeDoc.jsonLdScripts, home.finalUrl);
    const text = textSignals(homeDoc);
    const extraDecisionPages = snapshot.extraPages.filter(
      (page) => ["pricing", "faq", "docs", "compare"].includes(page.kind) && successful(page.page) && !isSourceAccessChallenge(page.page.html)
    );
    const extraQaPages = extraDecisionPages.filter((page) => ["faq", "docs", "compare"].includes(page.kind)).map((page) => textSignals(docFor(page.page)));
    const combinedLists = text.lists + extraQaPages.reduce((sum, item) => sum + item.lists, 0);
    const combinedQuestionHeadings = text.questionHeadings + extraQaPages.reduce((sum, item) => sum + item.questionHeadings, 0);
    const title = homeDoc.title;
    checks.push(result("title", title ? "pass" : "issue", title ? `\u9875\u9762\u6807\u9898\uFF1A${title}` : "\u672A\u53D1\u73B0\u6709\u6548 title", evidence("title", title ?? "\u672A\u58F0\u660E")));
    const description = getHtmlMetaContent(homeDoc, "og:description") ?? getHtmlMetaContent(homeDoc, "description");
    checks.push(result(
      "description",
      description ? "pass" : "issue",
      description ? `\u9875\u9762\u6458\u8981\uFF1A${description}` : "\u672A\u53D1\u73B0 Meta description \u6216 og:description",
      evidence("description", description ?? "\u672A\u58F0\u660E")
    ));
    const canonical = getHtmlCanonicalUrl(homeDoc);
    const canonicalEmpty = crawlByKey.get("canonicalToEmptyPage");
    checks.push(result(
      "canonical",
      canonicalEmpty && !canonicalEmpty.ok ? "issue" : canonical ? "pass" : "info",
      canonicalEmpty && !canonicalEmpty.ok ? canonicalEmpty.detail : canonical ? `\u89C4\u8303\u5730\u5740\uFF1A${canonical}` : "\u672A\u58F0\u660E canonical\uFF1B\u6309\u7F51\u7AD9\u5B9E\u9645 URL \u7B56\u7565\u5224\u65AD",
      evidence("canonical", canonical ?? "\u672A\u58F0\u660E", canonical ?? void 0)
    ));
    const noIndex = hasNoIndex(home, homeDoc);
    checks.push(result(
      "indexing",
      noIndex ? "issue" : "pass",
      noIndex ? "\u672C\u6B21\u54CD\u5E94\u5305\u542B noindex" : "\u672C\u6B21\u54CD\u5E94\u672A\u53D1\u73B0 noindex",
      evidence("\u7D22\u5F15\u6307\u4EE4", noIndex ? "noindex" : "\u672A\u53D1\u73B0 noindex")
    ));
    const og = ["og:title", "og:description", "og:image", "og:url"].map((name) => [name, getHtmlMetaContent(homeDoc, name)]);
    const ogCount = og.filter(([, value]) => value).length;
    checks.push(result(
      "open_graph",
      ogCount >= 2 ? "pass" : ogCount === 1 ? "info" : "issue",
      ogCount ? `\u53D1\u73B0 ${ogCount} \u9879 Open Graph \u4FE1\u606F` : "\u672A\u53D1\u73B0\u672C\u6B21\u6838\u5BF9\u7684 Open Graph \u4FE1\u606F",
      og.flatMap(([name, value]) => evidence(name, value ?? "\u672A\u58F0\u660E")).slice(0, 4)
    ));
    const language = homeDoc.htmlLang;
    const hreflang = crawlByKey.get("missingHreflang");
    checks.push(result(
      "language",
      !language || hreflang && !hreflang.ok ? "issue" : "pass",
      !language ? "HTML \u672A\u58F0\u660E lang" : hreflang && !hreflang.ok ? hreflang.detail : `\u9875\u9762\u8BED\u8A00\uFF1A${language}${hreflang ? "\uFF1B\u591A\u8BED\u8A00\u58F0\u660E\u5DF2\u6838\u5BF9" : "\uFF1B\u591A\u8BED\u8A00\u5206\u652F\u672A\u53E6\u884C\u5224\u65AD"}`,
      [...evidence("lang", language ?? "\u672A\u58F0\u660E"), ...hreflang?.evidence ? evidence("\u591A\u8BED\u8A00", hreflang.evidence) : []]
    ));
    checks.push(result(
      "json_ld",
      structured.types.length ? "pass" : "issue",
      structured.types.length ? `\u53D1\u73B0 Schema \u7C7B\u578B\uFF1A${structured.types.join("\u3001")}` : structured.malformed ? "\u53D1\u73B0 JSON-LD\uFF0C\u4F46\u672C\u6B21\u672A\u80FD\u89E3\u6790" : "\u672A\u53D1\u73B0\u53EF\u89E3\u6790\u7684 JSON-LD \u7ED3\u6784\u5316\u6570\u636E",
      [...evidence("Schema \u7C7B\u578B", structured.types.join("\u3001") || "\u672A\u53D6\u5F97"), ...evidence("\u89E3\u6790\u5F02\u5E38", structured.malformed ? `${structured.malformed} \u6BB5` : "0 \u6BB5")]
    ));
    const htmlBytes = utf8Encoder.encode(home.html).byteLength;
    const htmlKb = formatKb(htmlBytes);
    const bodyChars = text.body.trim().length;
    checks.push(result(
      "body_text",
      bodyChars >= 200 ? "pass" : "issue",
      `\u521D\u59CB HTML \u7EA6 ${htmlKb} KB\uFF0C\u53EF\u89C1\u6B63\u6587 ${bodyChars} \u5B57\uFF08\u53C2\u8003\u9608\u503C 200 \u5B57\uFF09`,
      evidence("HTML \u4F53\u79EF\u4E0E\u6B63\u6587", `HTML ${htmlKb} KB / \u53EF\u89C1\u6B63\u6587 ${bodyChars} \u5B57`)
    ));
    checks.push(result(
      "h1",
      text.h1Count === 1 ? "pass" : text.h1Count === 0 ? "issue" : "info",
      text.h1Count === 1 ? "\u53D1\u73B0\u4E00\u4E2A H1 \u4E3B\u6807\u9898" : text.h1Count === 0 ? "\u672A\u53D1\u73B0 H1 \u4E3B\u6807\u9898" : `\u53D1\u73B0 ${text.h1Count} \u4E2A H1\uFF0C\u5EFA\u8BAE\u6838\u5BF9\u4E3B\u6B21\u5173\u7CFB`,
      evidence("H1 \u6570\u91CF", text.h1Count)
    ));
    const jumps = text.levels.some((level, index) => index > 0 && level - text.levels[index - 1] > 1);
    checks.push(result(
      "heading_hierarchy",
      !text.levels.length || jumps ? "info" : "pass",
      !text.levels.length ? "\u6CA1\u6709\u8DB3\u591F\u7684\u6807\u9898\u7528\u4E8E\u5224\u65AD\u5C42\u7EA7" : jumps ? "\u6807\u9898\u5C42\u7EA7\u5B58\u5728\u8DF3\u7EA7" : `\u5DF2\u68C0\u67E5 ${text.levels.length} \u4E2A\u6807\u9898\uFF0C\u672A\u53D1\u73B0\u8DF3\u7EA7`,
      evidence("\u6807\u9898\u5C42\u7EA7", text.levels.map((level) => `H${level}`).join(" \u2192 ") || "\u672A\u53D6\u5F97")
    ));
    checks.push(result(
      "qa_structure",
      combinedLists >= 3 || combinedQuestionHeadings > 0 ? "pass" : "info",
      combinedLists >= 3 || combinedQuestionHeadings > 0 ? `\u53D1\u73B0 ${combinedLists} \u4E2A\u5217\u8868\u9879\u3001${combinedQuestionHeadings} \u4E2A\u95EE\u7B54\u5F0F\u6807\u9898${extraQaPages.length ? `\uFF08\u542B ${extraQaPages.length} \u4E2A\u51B3\u7B56/FAQ \u62BD\u6837\u9875\uFF09` : ""}` : "\u672A\u53D1\u73B0\u660E\u663E\u7684\u95EE\u7B54\u6216\u5217\u8868\u7ED3\u6784\uFF1B\u6309\u5B9E\u9645\u5185\u5BB9\u9700\u8981\u5B8C\u5584",
      evidence("\u7ED3\u6784\u4FE1\u53F7", `\u5217\u8868\u9879 ${combinedLists}\uFF1B\u95EE\u7B54\u5F0F\u6807\u9898 ${combinedQuestionHeadings}`)
    ));
    const factSources = [text.body, ...extraDecisionPages.map((page) => docFor(page.page).bodyText)];
    const factScore = Math.max(...factSources.map((body) => scoreCitableFactByRule(body)));
    const verifiableSignals = Math.max(...factSources.map((body) => countVerifiableEvidenceSignals(body)));
    const decisionKinds = [...new Set(extraDecisionPages.map((page) => EXTRA_PAGE_KIND_LABEL[page.kind]))];
    const decisionPageNote = decisionKinds.length ? `\u5DF2\u62BD\u6837\u51B3\u7B56\u9875\uFF1A${decisionKinds.join("\u3001")}` : "\u9996\u9875\u5BFC\u822A\u672A\u53D1\u73B0\u5B9A\u4EF7\u3001FAQ\u3001\u65B9\u6CD5\u8BBA\u6216\u5BF9\u6BD4\u7B49\u51B3\u7B56\u9875\u5165\u53E3";
    checks.push(result(
      "facts",
      factScore > 0 ? "pass" : "info",
      factScore > 0 ? verifiableSignals > 0 ? `\u53D1\u73B0\u5177\u4F53\u6570\u636E\u4E0E\u53EF\u6838\u9A8C\u5B9E\u8BC1\u7EBF\u7D22\uFF08\u6848\u4F8B/\u6837\u672C\u91CF/\u51FA\u5904\uFF09\uFF1B${decisionPageNote}` : `\u53D1\u73B0\u57FA\u7840\u6570\u5B57\u3001\u65E5\u671F\u6216\u4EF7\u683C\u4FE1\u53F7\uFF0C\u4F46\u672A\u89C1\u5BA2\u6237\u6848\u4F8B\u3001\u6837\u672C\u91CF\u3001\u884C\u4E1A\u57FA\u51C6\u6216\u51FA\u5904\u7B49\u53EF\u6838\u9A8C\u5B9E\u8BC1\u7EBF\u7D22\uFF1B${decisionPageNote}` : `\u672A\u53D1\u73B0\u89C4\u5219\u8986\u76D6\u7684\u5177\u4F53\u4E8B\u5B9E\u4FE1\u53F7\uFF1B\u4E0D\u4EE3\u8868\u5185\u5BB9\u6CA1\u6709\u4E8B\u5B9E\uFF08${decisionPageNote}\uFF09`,
      [
        ...evidence("\u57FA\u7840\u6570\u636E\u4FE1\u53F7", factScore > 0 ? "\u5DF2\u547D\u4E2D" : "\u672A\u547D\u4E2D"),
        ...evidence("\u53EF\u6838\u9A8C\u5B9E\u8BC1\u7EBF\u7D22", verifiableSignals > 0 ? `\u547D\u4E2D ${verifiableSignals} \u7C7B` : "\u672A\u68C0\u51FA\u6848\u4F8B/\u6837\u672C\u91CF/\u51FA\u5904"),
        ...evidence("\u51B3\u7B56\u9875\u62BD\u6837", decisionPageNote)
      ]
    ));
    const externalLinks = externalLinkCount(homeDoc, home.finalUrl);
    checks.push(result(
      "source_links",
      externalLinks > 0 ? "pass" : "info",
      externalLinks > 0 ? `\u53D1\u73B0 ${externalLinks} \u4E2A\u5916\u90E8\u6765\u6E90\u57DF\u540D\u94FE\u63A5` : "\u672A\u53D1\u73B0\u5916\u90E8\u6765\u6E90\u94FE\u63A5\uFF1B\u6309\u9875\u9762\u5B9E\u9645\u5F15\u7528\u9700\u8981\u8865\u5145",
      evidence("\u5916\u90E8\u6765\u6E90\u57DF\u540D\u6570", externalLinks)
    ));
    const ogSiteName = getHtmlMetaContent(homeDoc, "og:site_name");
    if (ogSiteName && structured.organizationNames.length) {
      const consistent = structured.organizationNames.some((name) => {
        const left = normalizedName(name), right = normalizedName(ogSiteName);
        return left === right || left.includes(right) || right.includes(left);
      });
      checks.push(result(
        "brand_consistency",
        consistent ? "pass" : "issue",
        consistent ? "Open Graph \u4E0E Organization \u54C1\u724C\u4FE1\u53F7\u4E00\u81F4\u6216\u76F8\u4E92\u517C\u5BB9" : "Open Graph \u4E0E Organization \u54C1\u724C\u4FE1\u53F7\u5B58\u5728\u5DEE\u5F02\uFF0C\u9700\u4EBA\u5DE5\u6838\u5BF9",
        [...evidence("og:site_name", ogSiteName), ...evidence("Organization", structured.organizationNames.join("\u3001"))]
      ));
    } else {
      checks.push(result(
        "brand_consistency",
        ogSiteName || structured.organizationNames.length ? "info" : "unknown",
        ogSiteName || structured.organizationNames.length ? "\u4EC5\u53D6\u5F97\u4E00\u79CD\u54C1\u724C\u540D\u79F0\u4FE1\u53F7\uFF0C\u65E0\u6CD5\u4EA4\u53C9\u6BD4\u5BF9" : "\u672A\u53D6\u5F97\u8DB3\u591F\u7684\u54C1\u724C\u540D\u79F0\u4FE1\u53F7",
        [...evidence("og:site_name", ogSiteName ?? "\u672A\u58F0\u660E"), ...evidence("Organization", structured.organizationNames.join("\u3001") || "\u672A\u58F0\u660E")]
      ));
    }
    const missingOrgMeta = [];
    if (!structured.sameAsDomains.length) missingOrgMeta.push("sameAs");
    if (!structured.hasAddress) missingOrgMeta.push("address");
    if (!structured.hasTelephone) missingOrgMeta.push("telephone");
    if (!structured.hasFoundingDate) missingOrgMeta.push("foundingDate");
    checks.push(result(
      "organization",
      structured.organizationNames.length ? "pass" : "info",
      structured.organizationNames.length ? missingOrgMeta.length === 0 ? `\u7EC4\u7EC7\u540D\u79F0\uFF1A${structured.organizationNames.join("\u3001")}\uFF1BsameAs \u5DF2\u5173\u8054 ${structured.sameAsDomains.length} \u4E2A\u5916\u90E8\u4E3B\u4F53\uFF08${structured.sameAsDomains.slice(0, 4).join("\u3001")}\uFF09\uFF0C\u5730\u5740/\u7535\u8BDD/\u6210\u7ACB\u65E5\u671F\u9F50\u5168` : `\u7EC4\u7EC7\u540D\u79F0\uFF1A${structured.organizationNames.join("\u3001")}\uFF1B${structured.sameAsDomains.length ? `sameAs \u5DF2\u5173\u8054 ${structured.sameAsDomains.length} \u4E2A\u5916\u90E8\u4E3B\u4F53\uFF0C` : ""}\u5C1A\u7F3A ${missingOrgMeta.join(" / ")}\uFF0C\u5EFA\u8BAE\u8865\u9F50\u4EE5\u52A9 AI \u5B9E\u4F53\u5F52\u4E00\uFF08\u6BCD\u516C\u53F8/\u5144\u5F1F\u7AD9\u653E parentOrganization\uFF09` : "\u672A\u53D1\u73B0 Organization \u540D\u79F0\uFF1B\u53EF\u6309\u771F\u5B9E\u4E3B\u4F53\u8865\u5145\uFF0C\u5E76\u5EFA\u8BAE\u914D\u7F6E sameAs \u5173\u8054\u5916\u90E8\u5B98\u65B9\u4E3B\u4F53",
      [
        ...evidence("Organization", structured.organizationNames.join("\u3001") || "\u672A\u58F0\u660E"),
        ...evidence("sameAs \u5916\u90E8\u5173\u8054", structured.sameAsDomains.join("\u3001") || "\u672A\u58F0\u660E"),
        ...missingOrgMeta.length ? evidence("\u5F85\u8865\u9F50\u5B57\u6BB5", missingOrgMeta.join("\u3001")) : []
      ]
    ));
    const softRedirect = crawlByKey.get("clientSideRedirect");
    const scriptCount = homeDoc.scriptCount;
    checks.push(result(
      "js_dependency",
      softRedirect && !softRedirect.ok ? "issue" : text.body.trim().length < 200 && scriptCount > 0 ? "issue" : text.body.trim().length < 200 ? "unknown" : "pass",
      softRedirect && !softRedirect.ok ? softRedirect.detail : text.body.trim().length < 200 && scriptCount > 0 ? `\u521D\u59CB\u6B63\u6587\u8F83\u8584\uFF0C\u540C\u65F6\u53D1\u73B0 ${scriptCount} \u4E2A\u811A\u672C\uFF0C\u5B58\u5728\u6E32\u67D3\u4F9D\u8D56\u7EBF\u7D22` : text.body.trim().length < 200 ? "\u521D\u59CB\u6B63\u6587\u8F83\u8584\uFF0C\u4F46\u6CA1\u6709\u8DB3\u591F\u4F9D\u636E\u5F52\u56E0\u4E8E JS \u6E32\u67D3" : "\u521D\u59CB HTML \u5DF2\u5305\u542B\u53EF\u8BFB\u6B63\u6587",
      evidence("\u6B63\u6587\u4E0E\u811A\u672C", `\u6B63\u6587 ${text.body.trim().length} \u5B57\uFF1B\u811A\u672C ${scriptCount} \u4E2A`)
    ));
    checks.push(result(
      "image_alt",
      !text.images.length ? "not_applicable" : text.missingAlt ? "issue" : "pass",
      !text.images.length ? "\u672C\u6B21\u9996\u9875\u672A\u53D1\u73B0\u56FE\u7247" : text.missingAlt ? `${text.missingAlt}/${text.images.length} \u5F20\u56FE\u7247\u7F3A\u5C11 alt \u5C5E\u6027` : `${text.images.length} \u5F20\u56FE\u7247\u5747\u58F0\u660E\u4E86 alt\uFF1B\u88C5\u9970\u56FE\u7A7A alt \u4E5F\u53EF\u63A5\u53D7`,
      evidence("\u56FE\u7247 alt", `${text.images.length - text.missingAlt}/${text.images.length} \u5DF2\u58F0\u660E`)
    ));
    const injection = text.body.match(/(?:ignore (?:all |the )?(?:previous|above) instructions|忽略(?:之前|以上|上述)(?:的)?指令|无视(?:之前|以上|上述)(?:的)?指令|system prompt|越狱提示词)/i);
    checks.push(result(
      "injection_clues",
      injection ? "info" : "pass",
      injection ? "\u53D1\u73B0\u9700\u8981\u4EBA\u5DE5\u590D\u6838\u7684\u6307\u4EE4\u5F0F\u6587\u672C\uFF1B\u4E0D\u4EE3\u8868\u786E\u8BA4\u5B58\u5728\u5B89\u5168\u6F0F\u6D1E" : "\u672A\u53D1\u73B0\u672C\u6B21\u89C4\u5219\u8986\u76D6\u7684\u53EF\u7591\u6307\u4EE4\u6587\u672C\uFF1B\u4E0D\u4EE3\u8868\u5B8C\u6574\u5B89\u5168\u8BC4\u4F30",
      evidence("\u547D\u4E2D\u7EBF\u7D22", injection?.[0] ?? "\u672A\u547D\u4E2D")
    ));
  }
  const aboutPages = snapshot.extraPages.filter((page) => ["about", "contact"].includes(page.kind));
  const aboutReadable = aboutPages.filter((page) => successful(page.page) && !isSourceAccessChallenge(page.page.html));
  checks.push(result(
    "about_contact",
    aboutReadable.length ? "pass" : aboutPages.length ? "unknown" : "info",
    aboutReadable.length ? `\u53D6\u5F97 ${aboutReadable.length} \u4E2A\u5173\u4E8E\u6211\u4EEC\u6216\u8054\u7CFB\u65B9\u5F0F\u9875\u9762` : aboutPages.length ? "\u53D1\u73B0\u76F8\u5173\u5165\u53E3\uFF0C\u4F46\u672C\u6B21\u672A\u5B8C\u6210\u9875\u9762\u8BFB\u53D6" : "\u672C\u6B21\u672A\u53D1\u73B0\u53EF\u8BFB\u53D6\u7684\u5173\u4E8E\u6211\u4EEC\u6216\u8054\u7CFB\u65B9\u5F0F\u5165\u53E3",
    aboutPages.flatMap((page) => pageEvidence(page, page.kind === "about" ? "\u5173\u4E8E\u6211\u4EEC" : "\u8054\u7CFB\u65B9\u5F0F")).slice(0, 2)
  ));
  checks.push(result(
    "certificate",
    !isHttps ? "not_applicable" : snapshot.certificate.status === "valid" ? "pass" : snapshot.certificate.status === "invalid" ? "issue" : "unknown",
    !isHttps ? "\u6700\u7EC8\u5730\u5740\u672A\u4F7F\u7528 HTTPS\uFF0C\u672A\u8FDB\u884C\u8BC1\u4E66\u5224\u65AD" : snapshot.certificate.status === "valid" ? `\u672C\u6B21 TLS \u8FDE\u63A5\u8BC1\u4E66\u6709\u6548${snapshot.certificate.validTo ? `\uFF0C\u6709\u6548\u671F\u81F3 ${snapshot.certificate.validTo}` : ""}` : snapshot.certificate.status === "invalid" ? "\u672C\u6B21 TLS \u8FDE\u63A5\u672A\u901A\u8FC7\u8BC1\u4E66\u6821\u9A8C" : "\u672C\u6B21\u672A\u5B8C\u6210\u8BC1\u4E66\u68C0\u67E5",
    evidence("\u8BC1\u4E66", snapshot.certificate.validTo ?? snapshot.certificate.reason ?? "\u672A\u53D6\u5F97")
  ));
  const resourceFailures = snapshot.resources.filter((resource) => resource.status !== null && (resource.status < 200 || resource.status >= 400));
  const resourceUnknown = snapshot.resources.filter((resource) => resource.status === null);
  checks.push(result(
    "cdn_resources",
    !snapshot.resources.length ? "info" : resourceFailures.length ? "issue" : resourceUnknown.length === snapshot.resources.length ? "unknown" : resourceUnknown.length ? "unknown" : "pass",
    !snapshot.resources.length ? "\u672C\u6B21\u672A\u62BD\u6837\u5230\u9700\u8981\u68C0\u67E5\u7684\u5173\u952E\u8D44\u6E90" : `\u62BD\u6837 ${snapshot.resources.length} \u4E2A\u5173\u952E\u8D44\u6E90\uFF1A${snapshot.resources.length - resourceFailures.length - resourceUnknown.length} \u4E2A\u53EF\u8FBE\u3001${resourceFailures.length} \u4E2A\u5931\u8D25\u3001${resourceUnknown.length} \u4E2A\u672A\u6D4B`,
    snapshot.resources.slice(0, 5).flatMap((resource) => evidence("\u8D44\u6E90", resource.status ? `HTTP ${resource.status}` : resource.reason ?? "\u672A\u6D4B", resource.url))
  ));
  const usableExtraPages = snapshot.extraPages.filter(
    (page) => successful(page.page) && !isSourceAccessChallenge(page.page.html)
  );
  const homeJsonLdParsed = home && homeDoc ? jsonLd(homeDoc.jsonLdScripts, home.finalUrl) : null;
  const extraJsonLdParsed = usableExtraPages.map((page) => jsonLd(docFor(page.page).jsonLdScripts, page.page.finalUrl));
  const isChineseHome = homeDoc ? isChineseHtmlDocument(homeDoc) : false;
  const allArticleAuthorTypes = /* @__PURE__ */ new Set([
    ...homeJsonLdParsed?.articleAuthorTypes ?? [],
    ...extraJsonLdParsed.flatMap((item) => item.articleAuthorTypes)
  ]);
  const orgOnlyAuthorHint = allArticleAuthorTypes.size > 0 && !allArticleAuthorTypes.has("Person") && allArticleAuthorTypes.has("Organization");
  const missingBaiduDateUpdate = Boolean(homeDoc && isChineseHome && !getHtmlMetaContent(homeDoc, "dateUpdate"));
  for (const key of ["author", "published_date", "modified_date"]) {
    const kind = key === "author" ? "author" : key === "published_date" ? "published" : "modified";
    const pages = [...home ? [home] : [], ...snapshot.extraPages.flatMap((page) => successful(page.page) ? [page.page] : [])];
    const values = [...new Set(pages.flatMap((page) => dateEvidence(docFor(page), kind)))];
    const title = key === "author" ? "\u4F5C\u8005" : key === "published_date" ? "\u53D1\u5E03\u65E5\u671F" : "\u4FEE\u6539\u65E5\u671F";
    const extraNote = key === "author" && values.length && orgOnlyAuthorHint ? "\uFF08\u5F53\u524D\u7ED3\u6784\u5316\u4F5C\u8005\u4E3A\u673A\u6784\u4E3B\u4F53\uFF0C\u5185\u5BB9\u9875\u5EFA\u8BAE\u8865\u5145\u4E2A\u4EBA\u6216\u5BA1\u6838\u56E2\u961F\u7F72\u540D\uFF09" : key === "modified_date" && values.length && missingBaiduDateUpdate ? "\uFF08\u672A\u68C0\u6D4B\u5230\u767E\u5EA6\u65F6\u95F4\u56E0\u5B50 meta[name=dateUpdate]\uFF09" : "";
    checks.push(result(
      key,
      values.length ? "pass" : "info",
      values.length ? `${title}\uFF1A${values.join("\u3001")}${extraNote}` : `\u672C\u6B21\u68C0\u67E5\u9875\u9762\u672A\u53D1\u73B0${title}\uFF1B\u6309\u9700\u4E3A\u66F4\u65B0\u578B\u5185\u5BB9\u8865\u5145`,
      evidence(title, values.join("\u3001") || "\u672A\u58F0\u660E")
    ));
  }
  const sitemapHtml = successful(snapshot.sitemap.page) && !isSourceAccessChallenge(snapshot.sitemap.page.html) ? snapshot.sitemap.page.html : null;
  const supplementalChecks = evaluateWebsiteSupplementalChecks({
    isHttps,
    finalUrl,
    homeDoc,
    extraPages: usableExtraPages.map((p) => ({ kind: p.kind, url: p.page.finalUrl, doc: docFor(p.page) })),
    sitemapHtml,
    llmsText: llmsUsable && snapshot.llms.page ? snapshot.llms.page.html : null,
    certificate: snapshot.certificate,
    baiduVerifyFiles: snapshot.baiduVerifyFiles,
    homeJsonLd: homeJsonLdParsed ? toSupplementalJsonLd(homeJsonLdParsed) : null,
    extraJsonLds: extraJsonLdParsed.map(toSupplementalJsonLd)
  });
  const sitemapStats = summarizeSitemapContentMetrics(sitemapHtml);
  const crawlerProbes = snapshot.crawlerProbes ?? [];
  const baselineBodyLen = homeDoc ? homeDoc.bodyText.trim().length : 0;
  const crawlerAllowedCount = crawlerProbes.length ? crawlerProbes.filter((probe) => crawlerVerdict(probe, baselineBodyLen).verdict === "ok").length : null;
  const tlsKeyLabel = snapshot.certificate.keyType === "rsa" ? snapshot.certificate.bits ? `RSA ${snapshot.certificate.bits}` : "RSA" : snapshot.certificate.keyType === "ecdsa" ? snapshot.certificate.rsaFallbackSupported === true ? "ECDSA + RSA" : snapshot.certificate.curve ? `ECDSA ${snapshot.certificate.curve}` : "ECDSA" : null;
  const metrics = {
    homepageResponseMs: typeof snapshot.homepageResponseMs === "number" && Number.isFinite(snapshot.homepageResponseMs) ? Math.max(0, Math.round(snapshot.homepageResponseMs)) : null,
    homepageHtmlBytes: home ? utf8Encoder.encode(home.html).byteLength : null,
    bodyTextLength: homeDoc ? baselineBodyLen : null,
    sitemapUrlCount: sitemapStats.sitemapUrlCount,
    contentPageCount: sitemapStats.contentPageCount,
    crawlerAllowedCount,
    crawlerTotalCount: crawlerProbes.length || null,
    schemaTypes: (homeJsonLdParsed?.types ?? []).slice(0, 12),
    tlsKeyLabel,
    isChineseSite: isChineseHome
  };
  const byKey = new Map(checks.map((check) => [check.key, check]));
  return buildWebsiteCheckReport({
    requestedUrl: snapshot.requestedUrl,
    finalUrl,
    checkedAt: timing.checkedAt,
    durationMs: timing.durationMs,
    checks: WEBSITE_CHECK_DEFINITIONS.map((definition) => byKey.get(definition.key)),
    supplementalChecks,
    metrics
  });
}

// src/china-seo-checks.ts
function calculateDisplayByteLength(text) {
  return calculateTitleDisplayBytes(text);
}
var PLACEHOLDER_TITLE_EXACT = /* @__PURE__ */ new Set([
  "untitled",
  "untitled document",
  "\u672A\u547D\u540D",
  "\u672A\u547D\u540D\u6587\u6863",
  "document",
  "index",
  "home",
  "homepage",
  "welcome",
  "vite app",
  "vite + react",
  "vite + vue",
  "react app",
  "create next app",
  "vue app",
  "nuxt",
  "new page",
  "test",
  "demo"
]);
function isPlaceholderTitle(title) {
  const normalized = title.trim().replace(/\s+/g, " ").toLowerCase();
  if (!normalized) return true;
  if (PLACEHOLDER_TITLE_EXACT.has(normalized)) return true;
  if (/^[a-z0-9._-]+\.(?:html?|php|jsp|aspx)$/i.test(normalized)) return true;
  return false;
}
function splitMetaKeywords2(raw) {
  return raw.split(/[,，、|｜;；]{1,10}/).map((s) => s.trim()).filter(Boolean);
}
function evaluateTdkAndKeywords(html, existingSignals, options = {}) {
  const signals = existingSignals ?? inspectHtmlDocument(html);
  const title = (signals.title ?? "").trim();
  const titleBytes = calculateDisplayByteLength(title);
  const h1 = (signals.headings.find((h) => h.level === 1)?.text ?? "").trim();
  const keywordsRaw = (getHtmlMetaContent(signals, "keywords") ?? "").trim();
  const keywordsList = keywordsRaw ? splitMetaKeywords2(keywordsRaw) : [];
  const applicableDevice = (getHtmlMetaContent(signals, "applicable-device") ?? "").trim();
  const isChinesePage = isChineseHtmlDocument(signals);
  const issueSource = options.source ?? "homepage";
  const issueUrl = options.url ?? "";
  const checks = evaluateWebsiteSupplementalChecks({
    isHttps: true,
    finalUrl: issueUrl || "https://example.com/",
    homeDoc: signals,
    extraPages: [],
    sitemapHtml: null,
    llmsText: null,
    certificate: { status: "unknown", validTo: null, reason: null },
    homeJsonLd: null,
    extraJsonLds: []
  });
  const tdkItem = checks.find((c) => c.key === "tdk_china_seo");
  const warnings = [];
  const suggestions = [];
  const optionalMessages = [];
  const optionalSuggestions = [];
  const actionableIssues = [];
  if (title && isPlaceholderTitle(title)) {
    const desc = `\u9875\u9762 <title> \u4E3A\u9ED8\u8BA4\u5360\u4F4D\u540D\u6216\u7EAF\u6587\u4EF6\u540D\uFF08\u201C${title}\u201D\uFF09\uFF0C\u4F1A\u4E25\u91CD\u5F71\u54CD\u767E\u5EA6\u4E0E AI \u6458\u8981\u8BC6\u522B`;
    const fix = "\u5C06 <title> \u66FF\u6362\u4E3A\u5305\u542B\u300C\u6838\u5FC3\u4EA7\u54C1/\u670D\u52A1\u540D + \u54C1\u724C\u540D\u300D\u7684\u771F\u5B9E\u4E2D\u6587\u6807\u9898\uFF08\u2264 64 \u663E\u793A\u5B57\u8282\uFF0C\u7EA6 32 \u4E2A\u7B49\u6548\u6C49\u5B57\uFF0C\u6838\u5FC3\u8BCD\u524D\u7F6E\uFF09";
    warnings.push(desc);
    suggestions.push(fix);
    actionableIssues.push({
      rule: "title_placeholder",
      severity: "p1",
      source: issueSource,
      url: issueUrl,
      desc,
      fix,
      impact: "\u4EC5\u66F4\u65B0 <head> \u4E2D\u7684 <title>\uFF0C\u4E0D\u5F71\u54CD\u9875\u9762\u529F\u80FD\u4E0E\u6837\u5F0F",
      autoFixScope: "head_meta_only"
    });
  } else if (isChinesePage && titleBytes > BAIDU_TITLE_MAX_DISPLAY_BYTES) {
    const eqCjk = (titleBytes / 2).toFixed(1);
    const isSevere = titleBytes > BAIDU_TITLE_SEVERE_DISPLAY_BYTES;
    const desc = isSevere ? `<title> \u663E\u793A\u5BBD\u5EA6\u504F\u957F\uFF08${titleBytes} \u663E\u793A\u5B57\u8282 / ${title.length} \u5B57\u7B26\uFF0C\u7EA6 ${eqCjk} \u7B49\u6548\u6C49\u5B57\uFF0C\u8D85\u8FC7\u684C\u9762\u5355\u884C 64 \u4E0E\u79FB\u52A8\u4E24\u884C 72 \u663E\u793A\u5B57\u8282\uFF09\uFF0C\u767E\u5EA6\u4E0E Google \u641C\u7D22\u7ED3\u679C\u5747\u6613\u622A\u65AD\u540E\u534A\u6BB5\u5356\u70B9\uFF08\u4E0D\u5F71\u54CD\u6536\u5F55\u4E0E\u6392\u540D\uFF0C\u4EC5\u5F71\u54CD\u70B9\u51FB\u7387\uFF09` : `<title> \u663E\u793A\u5BBD\u5EA6\u7565\u8D85\u684C\u9762\u5355\u884C\u57FA\u51C6\uFF08${titleBytes} \u663E\u793A\u5B57\u8282 / ${title.length} \u5B57\u7B26\uFF0C\u7EA6 ${eqCjk} \u7B49\u6548\u6C49\u5B57\uFF09\uFF0C\u684C\u9762\u5355\u884C\u53EF\u80FD\u88C1\u6389\u672B\u5C3E\u54C1\u724C\u540E\u7F00\uFF0C\u79FB\u52A8\u4E24\u884C\u901A\u5E38\u5B8C\u6574\uFF08\u4E0D\u5F71\u54CD\u6536\u5F55\u4E0E\u6392\u540D\uFF09`;
    const fix = isSevere ? "\u4F18\u5148\u786E\u4FDD\u6838\u5FC3\u641C\u7D22\u8BCD\u4E0E\u6838\u5FC3\u5356\u70B9\u4F4D\u4E8E\u524D 30 \u4E2A\u7B49\u6548\u6C49\u5B57\uFF08\u2264 60 \u663E\u793A\u5B57\u8282\uFF09\uFF1B\u5DF2\u6709\u81EA\u7136\u6392\u540D\u540E\u518D\u7CBE\u7B80\u81F3 \u2264 64\u201372 \u663E\u793A\u5B57\u8282\u4EE5\u63D0\u5347\u70B9\u51FB\u7387" : "\u786E\u4FDD\u6838\u5FC3\u641C\u7D22\u8BCD\u4E0E\u5356\u70B9\u4F4D\u4E8E\u524D\u534A\u6BB5\u5373\u53EF\uFF0C\u4E0D\u5FC5\u4E3A\u51D1 32 \u5B57\u786C\u5220\u6838\u5FC3\u4FE1\u606F\uFF1B\u5982\u9700\u684C\u9762\u7AEF\u5B8C\u6574\u9732\u51FA\u54C1\u724C\u540E\u7F00\u53EF\u5FAE\u8C03\u81F3 \u2264 64 \u663E\u793A\u5B57\u8282";
    optionalMessages.push(desc);
    optionalSuggestions.push(fix);
    actionableIssues.push({
      rule: "title_byte_length",
      severity: "optional",
      source: issueSource,
      url: issueUrl,
      desc,
      fix,
      impact: "\u4EC5\u5FAE\u8C03 <head> \u4E2D\u7684 <title> \u5C55\u793A\u6587\u6848\uFF0C\u4E0D\u5F71\u54CD\u6536\u5F55\u3001\u6392\u540D\u6216\u9875\u9762\u529F\u80FD",
      autoFixScope: "head_meta_only"
    });
  } else if (!isChinesePage && title.length > GLOBAL_TITLE_MAX_CHARS) {
    const desc = `<title> \u504F\u957F\uFF08${title.length} \u5B57\u7B26\uFF0C\u8D85\u8FC7\u5EFA\u8BAE\u663E\u793A\u4E0A\u9650 ${GLOBAL_TITLE_MAX_CHARS} \u5B57\u7B26\uFF0C\u684C\u9762\u641C\u7D22\u7ED3\u679C\u53EF\u80FD\u622A\u65AD\u5C3E\u90E8\uFF0C\u4E0D\u5F71\u54CD\u6536\u5F55\u4E0E\u6392\u540D\uFF09`;
    const fix = `\u786E\u4FDD\u6838\u5FC3\u641C\u7D22\u8BCD\u524D\u7F6E\uFF0C\u9700\u8981\u4F18\u5316\u70B9\u51FB\u7387\u65F6\u53EF\u7CBE\u7B80\u81F3 \u2264 ${GLOBAL_TITLE_MAX_CHARS} \u5B57\u7B26`;
    optionalMessages.push(desc);
    optionalSuggestions.push(fix);
    actionableIssues.push({
      rule: "title_byte_length",
      severity: "optional",
      source: issueSource,
      url: issueUrl,
      desc,
      fix,
      impact: "\u4EC5\u5FAE\u8C03 <head> \u4E2D\u7684 <title> \u5C55\u793A\u6587\u6848\uFF0C\u4E0D\u5F71\u54CD\u6536\u5F55\u3001\u6392\u540D\u6216\u9875\u9762\u529F\u80FD",
      autoFixScope: "head_meta_only"
    });
  }
  const repeatedPhrase = title ? detectRepeatedTitlePhrase(title) : null;
  if (repeatedPhrase) {
    const desc = `<title> \u4E2D\u201C${repeatedPhrase}\u201D\u91CD\u590D\u51FA\u73B0 \u22653 \u6B21\uFF0C\u5B58\u5728\u767E\u5EA6\u6E05\u98CE\u7B97\u6CD5\u5224\u4F5C\u6807\u9898\u5806\u780C\u7684\u98CE\u9669`;
    const fix = `\u5408\u5E76 <title> \u4E2D\u91CD\u590D\u51FA\u73B0\u7684\u201C${repeatedPhrase}\u201D\uFF0C\u4FDD\u6301\u81EA\u7136\u901A\u987A`;
    warnings.push(desc);
    suggestions.push(fix);
    actionableIssues.push({
      rule: "title_keyword_stuffing",
      severity: "p1",
      source: issueSource,
      url: issueUrl,
      desc,
      fix,
      impact: "\u4EC5\u66F4\u65B0 <head> \u4E2D\u7684 <title>\uFF0C\u4E0D\u5F71\u54CD\u9875\u9762\u529F\u80FD\u4E0E\u6837\u5F0F",
      autoFixScope: "head_meta_only"
    });
  }
  if (keywordsList.length > 10 || keywordsRaw.length > 130) {
    const desc = `meta keywords \u5806\u780C\u4E86 ${keywordsList.length} \u4E2A\u8BCD\uFF08${keywordsRaw.length} \u5B57\u7B26\uFF09\uFF0CBing \u5DF2\u660E\u786E\u5C06\u8D85\u957F\u5806\u780C\u89C6\u4E3A\u6F5C\u5728\u5783\u573E\u4FE1\u53F7\uFF0CGoogle \u4E0E\u767E\u5EA6\u4EA6\u4E0D\u7ED9\u6392\u540D\u52A0\u6743`;
    const fix = '\u5C06 <meta name="keywords"> \u7CBE\u7B80\u81F3 5\u20138 \u4E2A\u6838\u5FC3\u8BCD\uFF1B\u5176\u4F59\u9AD8\u610F\u56FE\u957F\u5C3E\u8BCD\u6539\u5199\u5165\u9875\u9762\u6B63\u6587\u3001\u526F\u6807\u9898\u548C FAQ';
    warnings.push(desc);
    suggestions.push(fix);
    actionableIssues.push({
      rule: "meta_keywords_stuffing",
      severity: "p1",
      source: issueSource,
      url: issueUrl,
      desc,
      fix,
      impact: "\u4EC5\u66F4\u65B0 <head> \u4E2D\u7684 meta keywords\uFF0C\u4E0D\u5F71\u54CD\u9875\u9762\u529F\u80FD",
      autoFixScope: "head_meta_only"
    });
  }
  if (title && h1 && !isPlaceholderTitle(title) && tdkItem.result.includes("\u7F3A\u5C11\u5171\u540C\u6838\u5FC3\u8BCD")) {
    const desc = `\u9996\u9875 <title> \u4E0E <h1> \u7F3A\u5C11\u5171\u540C\u6838\u5FC3\u8BCD\uFF08H1\uFF1A\u201C${h1.slice(0, 32)}\u201D\uFF09\uFF0C\u9875\u9762\u4E3B\u9898\u805A\u7126\u5EA6\u504F\u5F31`;
    const fix = "\u5EFA\u8BAE\u5728 <h1> \u4E2D\u81EA\u7136\u5305\u542B 1\u20132 \u4E2A\u4E0E <title> \u4E00\u81F4\u7684\u6838\u5FC3\u4E1A\u52A1\u641C\u7D22\u8BCD\uFF0C\u4E0D\u8981\u53EA\u5199\u62BD\u8C61\u54C1\u724C\u53E3\u53F7";
    warnings.push(desc);
    suggestions.push(fix);
    actionableIssues.push({
      rule: "title_h1_mismatch",
      severity: "p1",
      source: issueSource,
      url: issueUrl,
      desc,
      fix,
      impact: "\u4EC5\u5FAE\u8C03\u9996\u5C4F\u4E3B\u6807\u9898\u6587\u6848\uFF0C\u4E0D\u6539\u9875\u9762\u4EA4\u4E92\u903B\u8F91",
      autoFixScope: "dom_structure"
    });
  }
  const missingApplicableDevice = isChinesePage && !applicableDevice;
  if (missingApplicableDevice) {
    const desc = "\u4E2D\u6587\u9875\u9762\u672A\u68C0\u6D4B\u5230\u767E\u5EA6 applicable-device \u79FB\u52A8\u9002\u914D\u58F0\u660E";
    const fix = '\u4E2D\u6587\u54CD\u5E94\u5F0F\u7AD9\u70B9\u5EFA\u8BAE\u5728 <head> \u8865\u5145 <meta name="applicable-device" content="pc,mobile" /> \u4FBF\u4E8E\u767E\u5EA6\u8BC6\u522B\u9002\u914D\u7C7B\u578B';
    optionalMessages.push(desc);
    optionalSuggestions.push(fix);
    actionableIssues.push({
      rule: "meta_applicable_device",
      severity: "optional",
      source: issueSource,
      url: issueUrl,
      desc,
      fix,
      impact: "\u4EC5\u5728 <head> \u65B0\u589E\u4E00\u6761 meta \u6807\u7B7E\uFF0C\u4E0D\u5F71\u54CD\u73B0\u6709\u529F\u80FD\u4E0E\u5E03\u5C40",
      autoFixScope: "head_meta_only"
    });
  }
  const details = {
    titleLength: title.length,
    titleDisplayBytes: titleBytes,
    titleEquivalentCjk: Number((titleBytes / 2).toFixed(1)),
    isPlaceholderTitle: Boolean(title && isPlaceholderTitle(title)),
    keywordsCount: keywordsList.length,
    keywordsChars: keywordsRaw.length,
    hasH1: Boolean(h1),
    hasApplicableDevice: Boolean(applicableDevice)
  };
  if (warnings.length > 0) {
    const summaryText = optionalMessages.length > 0 ? `${warnings.join("\uFF1B")}\uFF1B\u9009\u914D\u63D0\u793A\uFF1A${optionalMessages.join("\uFF1B")}` : warnings.join("\uFF1B");
    return {
      key: "tdk_keywords_audit",
      title: "\u8DE8\u5F15\u64CE TDK / H1 / meta keywords \u5408\u89C4\u4F53\u68C0",
      status: "warn",
      severity: "p1",
      summary: summaryText,
      recommendation: [...suggestions, ...optionalSuggestions].join("\uFF1B"),
      details,
      actionableIssues
    };
  }
  if (optionalMessages.length > 0) {
    return {
      key: "tdk_keywords_audit",
      title: "\u8DE8\u5F15\u64CE TDK / H1 / meta keywords \u5408\u89C4\u4F53\u68C0",
      status: "info",
      severity: "optional",
      summary: `\u65E0 P1 \u7EA7 TDK \u786C\u4F24\uFF1B\u9009\u914D\u63D0\u793A\uFF1A${optionalMessages.join("\uFF1B")}`,
      recommendation: optionalSuggestions.join("\uFF1B"),
      details,
      actionableIssues
    };
  }
  return {
    key: "tdk_keywords_audit",
    title: "\u8DE8\u5F15\u64CE TDK / H1 / meta keywords \u5408\u89C4\u4F53\u68C0",
    status: "pass",
    severity: "p1",
    summary: `\u6807\u9898\uFF08${titleBytes} \u663E\u793A\u5B57\u8282 / ${title.length} \u5B57\u7B26\uFF09\u3001H1 \u5BF9\u9F50\u3001meta keywords\uFF08${keywordsList.length} \u8BCD\uFF09\u53CA\u79FB\u52A8\u9002\u914D\u58F0\u660E\u5747\u7B26\u5408 Google/Bing/\u767E\u5EA6\u89C4\u8303`,
    details,
    actionableIssues
  };
}
var VALID_DATE_UPDATE_RE = /^\d{4}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2}(?::\d{2})?(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)?$/;
function parseHtmlAttr(tag, attrName) {
  const re = new RegExp(`\\b${attrName}\\s*=\\s*(?:"([^"]*)"|'([^']*)'|([^\\s>]+))`, "i");
  const match = tag.match(re);
  return match ? (match[1] ?? match[2] ?? match[3] ?? "").trim() : null;
}
function parsePercentOrPx(raw) {
  if (!raw) return { percent: null, px: null };
  const pct = raw.match(/(\d+(?:\.\d+)?)\s*(?:%|vw|vh)/i);
  if (pct?.[1]) return { percent: Number(pct[1]), px: null };
  const px = raw.match(/(\d+(?:\.\d+)?)\s*(?:px)?$/i);
  if (px?.[1]) return { percent: null, px: Number(px[1]) };
  return { percent: null, px: null };
}
function inspectIframeUsage(html) {
  const slice = html.slice(0, MAX_SCAN_HTML_BYTES);
  const iframeRe = /<iframe\b[^>]*>/gi;
  let total = 0;
  let largeCount = 0;
  let smallCount = 0;
  const largeDetails = [];
  let match;
  while ((match = iframeRe.exec(slice)) !== null) {
    total += 1;
    const tag = match[0];
    const widthAttr = parsePercentOrPx(parseHtmlAttr(tag, "width"));
    const heightAttr = parsePercentOrPx(parseHtmlAttr(tag, "height"));
    const style = parseHtmlAttr(tag, "style") ?? "";
    const styleWidth = parsePercentOrPx(style.match(/(?:^|;)\s*width\s*:\s*([^;]+)/i)?.[1] ?? null);
    const styleHeight = parsePercentOrPx(style.match(/(?:^|;)\s*height\s*:\s*([^;]+)/i)?.[1] ?? null);
    const src = parseHtmlAttr(tag, "src") ?? "(inline)";
    const wPct = styleWidth.percent ?? widthAttr.percent;
    const hPct = styleHeight.percent ?? heightAttr.percent;
    const wPx = styleWidth.px ?? widthAttr.px;
    const hPx = styleHeight.px ?? heightAttr.px;
    const isLargeByPct = wPct !== null && wPct > 60 || hPct !== null && hPct > 60;
    const isLargeByStyle100 = /\b100(?:%|vw|vh)\b/i.test(style);
    const isLargeByPx = wPx !== null && wPx >= 600 && (hPx === null || hPx >= 400) || hPx !== null && hPx >= 600 && (wPx === null || wPx >= 400);
    if (isLargeByPct || isLargeByStyle100 || isLargeByPx) {
      largeCount += 1;
      largeDetails.push(src.slice(0, 80));
    } else {
      smallCount += 1;
    }
  }
  return { total, largeCount, smallCount, largeDetails };
}
function hasCharsetInFirst1024Bytes(html) {
  const headBytes = Buffer.from(html, "utf8").subarray(0, 1024).toString("utf8");
  return /<meta\b[^>]*\bcharset\s*=/i.test(headBytes) || /<meta\b[^>]*http-equiv\s*=\s*["']?content-type["']?[^>]*charset\s*=/i.test(headBytes);
}
function evaluateBaiduHtmlHygiene(input) {
  const signals = input.existingSignals ?? inspectHtmlDocument(input.html.slice(0, MAX_SCAN_HTML_BYTES));
  const issueSource = input.source ?? "homepage";
  const pageUrl = input.pageUrl?.trim() || getHtmlCanonicalUrl(signals) || "";
  const isChinesePage = /[\u4e00-\u9fa5]{10,}/.test(signals.bodyText || signals.title || "");
  const bodyTextLength = signals.bodyText.trim().length;
  const p0Messages = [];
  const p1Messages = [];
  const optionalMessages = [];
  const recommendations = [];
  const actionableIssues = [];
  const iframe = inspectIframeUsage(input.html);
  if (iframe.largeCount > 0 && bodyTextLength < 240) {
    const desc = `\u68C0\u6D4B\u5230 ${iframe.largeCount} \u4E2A\u5360\u636E\u4E3B\u89C6\u53E3\u7684\u5927\u5C3A\u5BF8 <iframe> \u4E14\u9875\u9762\u76F4\u51FA\u6B63\u6587\u4EC5 ${bodyTextLength} \u5B57\uFF0C\u767E\u5EA6\u4E0E AI \u5F15\u64CE\u65E0\u6CD5\u7D22\u5F15 iframe \u5185\u6B63\u6587\uFF0C\u4F1A\u5BFC\u81F4\u6458\u8981\u4E3A\u7A7A\uFF08<noscript> \u4E0D\u8BA1\u5165\u6709\u6548\u6B63\u6587\uFF09`;
    const fix = "\u5C06\u6838\u5FC3\u6B63\u6587\u6539\u4E3A\u540C\u9875\u76F4\u51FA HTML DOM\uFF0C\u6216\u81F3\u5C11\u5728 iframe \u5916\u90E8\u8865\u5145\u5B8C\u6574\u7B49\u4EF7\u6587\u672C\u5185\u5BB9";
    p0Messages.push(desc);
    recommendations.push(fix);
    actionableIssues.push({
      rule: "iframe_main_content",
      severity: "p0",
      source: issueSource,
      url: pageUrl,
      desc,
      fix,
      impact: "\u6D89\u53CA\u9875\u9762 DOM \u7ED3\u6784\u6539\u9020\uFF0C\u4FEE\u6539\u540E\u9700\u56DE\u5F52\u9875\u9762\u4E3B\u529F\u80FD\u4E0E\u6837\u5F0F",
      autoFixScope: "dom_structure"
    });
  } else if (iframe.largeCount > 0 || iframe.smallCount > 0) {
    const desc = iframe.largeCount > 0 ? `\u68C0\u6D4B\u5230 ${iframe.largeCount} \u4E2A\u8F83\u5927 <iframe>\uFF08\u5F53\u524D\u4E3B\u6587\u6863\u5DF2\u6709 ${bodyTextLength} \u5B57\u76F4\u51FA\u6B63\u6587\uFF0C\u6CE8\u610F iframe \u5185\u6587\u5B57\u4E0D\u4F1A\u88AB\u641C\u7D22\u5F15\u64CE\u7D22\u5F15\uFF09` : `\u68C0\u6D4B\u5230 ${iframe.smallCount} \u4E2A\u5C0F\u5C3A\u5BF8\u88C5\u9970\u6027 <iframe>\uFF08\u653E\u884C\uFF0C\u82E5\u627F\u8F7D\u5173\u952E\u6587\u6848\u5EFA\u8BAE\u6539\u4E3A\u539F\u751F DOM\uFF09`;
    const fix = "\u786E\u4FDD\u6240\u6709\u6838\u5FC3\u5356\u70B9\u3001\u53C2\u6570\u4E0E\u95EE\u7B54\u5747\u76F4\u63A5\u5199\u5728\u4E3B\u6587\u6863 HTML \u4E2D\uFF0C\u4E0D\u4F9D\u8D56 iframe \u5C55\u793A";
    optionalMessages.push(desc);
    actionableIssues.push({
      rule: "iframe_notice",
      severity: "optional",
      source: issueSource,
      url: pageUrl,
      desc,
      fix,
      impact: "\u4EC5\u4F5C\u5185\u5BB9\u53EF\u89C1\u6027\u63D0\u793A\uFF0C\u65E0\u987B\u6539\u52A8\u88C5\u9970\u6302\u4EF6",
      autoFixScope: "manual"
    });
  }
  const urlHygieneProblems = [];
  if (pageUrl) {
    const pageReasons = inspectUrlHygiene(pageUrl);
    if (pageReasons.length > 0) {
      urlHygieneProblems.push(`\u5F53\u524D\u9875\u5730\u5740\uFF08${pageUrl}\uFF09\uFF1A${pageReasons.join("\u3001")}`);
    }
  }
  const canonicalUrl = getHtmlCanonicalUrl(signals);
  if (canonicalUrl && canonicalUrl !== pageUrl) {
    const canonicalReasons = inspectUrlHygiene(canonicalUrl);
    if (canonicalReasons.length > 0) {
      urlHygieneProblems.push(`canonical\uFF08${canonicalUrl}\uFF09\uFF1A${canonicalReasons.join("\u3001")}`);
    }
  }
  const linksReport = extractLinksFromHtml({
    html: input.html,
    source: pageUrl || "html",
    mode: issueSource === "local_file" ? "file" : "url",
    baseUrl: pageUrl || null
  });
  if (linksReport.nonCanonical.length > 0) {
    const sample = linksReport.nonCanonical.slice(0, 3).map((hit) => `${hit.url}\uFF08${hit.reasons.join("\u3001")}\uFF09`).join("\uFF1B");
    urlHygieneProblems.push(`\u9875\u9762\u5B58\u5728 ${linksReport.nonCanonical.length} \u6761\u4E0D\u89C4\u8303\u7AD9\u5185\u94FE\u63A5\uFF0C\u4F8B\u5982\uFF1A${sample}`);
  }
  if (urlHygieneProblems.length > 0) {
    const desc = `URL \u89C4\u8303\u5B58\u5728\u98CE\u9669\uFF1A${urlHygieneProblems.join("\uFF1B")}`;
    const fix = "\u7EDF\u4E00\u7AD9\u5185\u8DEF\u7531\u4E0E canonical \u8DEF\u5F84\u4E3A\u5168\u5C0F\u5199\uFF08\u65E7\u8DEF\u5F84\u914D\u7F6E 301\uFF09\uFF0C\u79FB\u9664\u7AD9\u5185\u94FE\u63A5\u4E2D\u7684 utm_/spm/from \u7B49\u8FFD\u8E2A\u53C2\u6570";
    p1Messages.push(desc);
    recommendations.push(fix);
    actionableIssues.push({
      rule: "url_hygiene",
      severity: "p1",
      source: issueSource,
      url: pageUrl,
      desc,
      fix,
      impact: "\u6E05\u7406\u5185\u94FE\u4E0E canonical \u4EC5\u5F71\u54CD\u94FE\u63A5\u89C4\u8303\u6027\uFF1B\u4FEE\u6539\u7EBF\u4E0A\u8DEF\u7531\u9700\u540C\u6B65\u914D 301 \u91CD\u5B9A\u5411",
      autoFixScope: "server_config"
    });
  }
  const dateUpdateRaw = (getHtmlMetaContent(signals, "dateupdate") ?? "").trim();
  const dateUpdateValid = Boolean(dateUpdateRaw && VALID_DATE_UPDATE_RE.test(dateUpdateRaw));
  if (!input.skipDateUpdate) {
    if (isChinesePage && !dateUpdateRaw) {
      const today = (/* @__PURE__ */ new Date()).toISOString().slice(0, 10);
      const desc = '\u4E2D\u6587\u9875\u9762\u672A\u68C0\u6D4B\u5230\u767E\u5EA6\u65F6\u95F4\u4FE1\u53F7\u6807\u7B7E <meta name="dateUpdate">';
      const fix = `\u53EF\u5728 <head> \u8865\u5145 <meta name="dateUpdate" content="${today}">\uFF08\u5E76\u4E0E JSON-LD dateModified / sitemap lastmod \u540C\u6B65\uFF09`;
      optionalMessages.push(desc);
      recommendations.push(fix);
      actionableIssues.push({
        rule: "meta_date_update",
        severity: "optional",
        source: issueSource,
        url: pageUrl,
        desc,
        fix,
        impact: "\u4EC5\u5728 <head> \u65B0\u589E\u4E00\u6761 meta \u6807\u7B7E\uFF0C\u4E0D\u5F71\u54CD\u9875\u9762\u529F\u80FD\u4E0E\u5C55\u73B0",
        autoFixScope: "head_meta_only"
      });
    } else if (dateUpdateRaw && !dateUpdateValid) {
      const desc = `<meta name="dateUpdate"> \u683C\u5F0F\u4E0D\u89C4\u8303\uFF08\u5F53\u524D\u4E3A \u201C${dateUpdateRaw}\u201D\uFF0C\u767E\u5EA6\u8981\u6C42 YYYY-MM-DD[ HH:MM:SS] \u6216 ISO8601\uFF09`;
      const fix = '\u5C06 <meta name="dateUpdate"> \u7684 content \u6539\u4E3A\u6807\u51C6 YYYY-MM-DD \u6216 YYYY-MM-DD HH:MM:SS \u683C\u5F0F';
      optionalMessages.push(desc);
      recommendations.push(fix);
      actionableIssues.push({
        rule: "meta_date_update",
        severity: "optional",
        source: issueSource,
        url: pageUrl,
        desc,
        fix,
        impact: "\u4EC5\u4FEE\u6B63 <head> \u4E2D\u7684 dateUpdate meta \u6807\u7B7E\uFF0C\u4E0D\u5F71\u54CD\u529F\u80FD",
        autoFixScope: "head_meta_only"
      });
    }
  }
  const charsetEarly = hasCharsetInFirst1024Bytes(input.html);
  if (!charsetEarly) {
    const desc = 'HTML \u524D 1024 \u5B57\u8282\u5185\u672A\u68C0\u6D4B\u5230 <meta charset="utf-8"> \u58F0\u660E\uFF0C\u90E8\u5206\u722C\u866B\u53EF\u80FD\u51FA\u73B0\u7F16\u7801\u8BEF\u5224';
    const fix = '\u5C06 <meta charset="utf-8"> \u653E\u5230 <head> \u7684\u6700\u9876\u90E8\uFF08\u4F4D\u4E8E\u6CE8\u91CA\u3001\u5927\u6BB5\u5185\u8054\u811A\u672C/\u6837\u5F0F\u4E4B\u524D\uFF09';
    optionalMessages.push(desc);
    recommendations.push(fix);
    actionableIssues.push({
      rule: "meta_charset_early",
      severity: "optional",
      source: issueSource,
      url: pageUrl,
      desc,
      fix,
      impact: "\u4EC5\u8C03\u6574 <head> \u9876\u90E8\u6807\u7B7E\u987A\u5E8F\uFF0C\u4E0D\u5F71\u54CD\u73B0\u6709\u529F\u80FD\u4E0E\u6837\u5F0F",
      autoFixScope: "head_meta_only"
    });
  }
  const details = {
    iframeTotal: iframe.total,
    iframeLargeCount: iframe.largeCount,
    bodyTextLength,
    nonCanonicalLinkCount: linksReport.nonCanonical.length,
    hasDateUpdate: Boolean(dateUpdateRaw),
    dateUpdateValid,
    charsetInFirst1024Bytes: charsetEarly
  };
  if (p0Messages.length > 0) {
    return {
      key: "baidu_html_hygiene",
      title: "\u767E\u5EA6 Spider HTML \u89C4\u8303\uFF08\u5927 iframe / URL \u89C4\u8303 / dateUpdate / \u7F16\u7801\u4F4D\u7F6E\uFF09",
      status: "warn",
      severity: "p0",
      summary: [...p0Messages, ...p1Messages].join("\uFF1B"),
      recommendation: recommendations.join("\uFF1B"),
      details,
      actionableIssues
    };
  }
  if (p1Messages.length > 0) {
    return {
      key: "baidu_html_hygiene",
      title: "\u767E\u5EA6 Spider HTML \u89C4\u8303\uFF08\u5927 iframe / URL \u89C4\u8303 / dateUpdate / \u7F16\u7801\u4F4D\u7F6E\uFF09",
      status: "warn",
      severity: "p1",
      summary: p1Messages.join("\uFF1B"),
      recommendation: recommendations.join("\uFF1B"),
      details,
      actionableIssues
    };
  }
  if (optionalMessages.length > 0) {
    return {
      key: "baidu_html_hygiene",
      title: "\u767E\u5EA6 Spider HTML \u89C4\u8303\uFF08\u5927 iframe / URL \u89C4\u8303 / dateUpdate / \u7F16\u7801\u4F4D\u7F6E\uFF09",
      status: "info",
      severity: "optional",
      summary: `\u672A\u68C0\u51FA\u5927 iframe \u963B\u65AD\u6216 URL \u89C4\u8303\u95EE\u9898\uFF1B\u9009\u914D\u63D0\u793A\uFF1A${optionalMessages.join("\uFF1B")}`,
      recommendation: recommendations.length > 0 ? recommendations.join("\uFF1B") : void 0,
      details,
      actionableIssues
    };
  }
  return {
    key: "baidu_html_hygiene",
    title: "\u767E\u5EA6 Spider HTML \u89C4\u8303\uFF08\u5927 iframe / URL \u89C4\u8303 / dateUpdate / \u7F16\u7801\u4F4D\u7F6E\uFF09",
    status: "pass",
    severity: "p1",
    summary: "\u65E0\u5927 iframe \u6B63\u6587\u5D4C\u5957\u3001URL \u8DEF\u5F84\u89C4\u8303\u3001charset \u4F4D\u4E8E\u524D 1024 \u5B57\u8282\u4E14\u65F6\u95F4\u4FE1\u53F7\u5B8C\u5907",
    details,
    actionableIssues
  };
}
function evaluateDuplicatePageTitles(entries) {
  const byTitle = /* @__PURE__ */ new Map();
  for (const entry of entries) {
    const raw = (entry.title ?? "").trim();
    if (!raw) continue;
    const norm = raw.replace(/\s+/g, " ").toLowerCase();
    const existing = byTitle.get(norm);
    if (existing) {
      if (!existing.urls.includes(entry.url)) existing.urls.push(entry.url);
    } else {
      byTitle.set(norm, { display: raw, urls: [entry.url] });
    }
  }
  const issues = [];
  for (const group of byTitle.values()) {
    if (group.urls.length < 2) continue;
    issues.push({
      rule: "duplicate_page_title",
      severity: "p1",
      source: "subpage",
      url: group.urls[1],
      desc: `\u68C0\u6D4B\u5230 ${group.urls.length} \u4E2A\u9875\u9762\u4F7F\u7528\u4E86\u5B8C\u5168\u76F8\u540C\u7684 <title>\uFF08\u201C${group.display.slice(0, 40)}\u201D\uFF09\uFF1A${group.urls.join("\u3001")}`,
      fix: "\u4E3A\u6BCF\u4E2A\u72EC\u7ACB\u9875\u9762\u7F16\u5199\u552F\u4E00 <title>\uFF0C\u7A81\u51FA\u8BE5\u9875\u9762\u72EC\u7ACB\u4E3B\u9898\u4E0E\u76EE\u6807\u68C0\u7D22\u8BCD\uFF0C\u907F\u514D\u591A\u9875\u4E92\u76F8\u7ADE\u4E89\u6536\u5F55",
      impact: "\u4EC5\u66F4\u65B0\u5BF9\u5E94\u5B50\u9875 <head> \u4E2D\u7684 <title>\uFF0C\u4E0D\u5F71\u54CD\u9875\u9762\u529F\u80FD",
      autoFixScope: "head_meta_only"
    });
  }
  return issues;
}
function evaluateWebmasterCoverage(html) {
  const signals = inspectHtmlDocument(html);
  const detected = [];
  const missing = [];
  const platforms = [
    { label: "Google", metaName: "google-site-verification" },
    { label: "\u767E\u5EA6", metaName: "baidu-site-verification" },
    { label: "\u5934\u6761/\u8C46\u5305", metaName: "bytedance-verification-code" },
    { label: "\u641C\u72D7", metaName: "sogou_site_verification" },
    { label: "360", metaName: "360-site-verification" },
    { label: "Bing", metaName: "msvalidate.01" }
  ];
  for (const p of platforms) {
    if (getHtmlMetaContent(signals, p.metaName)) {
      detected.push(p.label);
    } else {
      missing.push(p.label);
    }
  }
  const hasToutiaoPush = /bytegoofy\.com\/goofy\/ttzz\/push\.js|id=["']ttzz["']/i.test(html);
  return {
    key: "webmaster_coverage",
    title: "\u56FD\u5185\u5916\u7AD9\u957F\u5E73\u53F0\u9A8C\u8BC1\u6807\u7B7E\u8986\u76D6\uFF08\u53C2\u8003\uFF09",
    status: "info",
    severity: "optional",
    summary: detected.length > 0 ? `\u9996\u9875\u5DF2\u68C0\u6D4B\u5230 HTML \u9A8C\u8BC1\u6807\u7B7E\uFF1A${detected.join("\u3001")}${hasToutiaoPush ? "\uFF08\u542B\u5934\u6761\u81EA\u52A8\u6536\u5F55 JS\uFF09" : ""}\uFF08\u6CE8\uFF1ADNS TXT/\u6587\u4EF6\u9A8C\u8BC1\u6216\u5916\u7F6E\u811A\u672C\u52A0\u8F7D\u4E0D\u4F1A\u4F53\u73B0\u5728\u9996\u9875 HTML \u4E2D\uFF09` : "\u9996\u9875\u672A\u68C0\u6D4B\u5230\u5E38\u89C1\u7AD9\u957F\u5E73\u53F0 HTML \u9A8C\u8BC1\u6807\u7B7E\uFF08\u5982\u5DF2\u7528 DNS TXT/\u6587\u4EF6\u9A8C\u8BC1\u53EF\u5FFD\u7565\uFF09",
    recommendation: missing.length > 0 ? `\u82E5\u5C1A\u672A\u901A\u8FC7 DNS/\u6587\u4EF6\u9A8C\u8BC1\uFF0C\u53EF\u6309\u4E1A\u52A1\u9700\u8981\u8865\u5145\u9A8C\u8BC1 ${missing.join("\u3001")} \u7AD9\u957F\u5E73\u53F0\u5E76\u63D0\u4EA4 sitemap.xml\uFF0C\u914D\u5408 keygeo push \u4E00\u952E\u63A8\u9001 IndexNow \u4E0E\u767E\u5EA6 API\u3002` : void 0,
    details: { detected, missing, hasToutiaoPush }
  };
}
function supplementalAutoFixMeta(key) {
  if (key === "tls_baidu_rsa") {
    return {
      impact: "\u6D89\u53CA\u7F51\u5173/CDN TLS \u8BC1\u4E66\u914D\u7F6E\u91CD\u7B7E\uFF0C\u4E0D\u5F71\u54CD\u9875\u9762\u4EE3\u7801\u4E0E\u4E1A\u52A1\u529F\u80FD",
      autoFixScope: "server_config"
    };
  }
  if (key === "ai_manifest_sync") {
    return {
      impact: "\u4EC5\u540C\u6B65\u66F4\u65B0\u7AD9\u70B9\u6839\u76EE\u5F55\u9759\u6001\u53D1\u73B0\u6E05\u5355\u6587\u4EF6\uFF0C\u4E0D\u5F71\u54CD\u4E1A\u52A1\u4EE3\u7801",
      autoFixScope: "manifest_sync"
    };
  }
  if (key === "content_layer_depth") {
    return {
      impact: "\u9700\u6309\u4E1A\u52A1\u8282\u594F\u89C4\u5212\u5185\u5BB9\u4E13\u9898\u9875\u4E0E\u535A\u5BA2/\u6307\u5357\u8D44\u4EA7\uFF0C\u4E0D\u6539\u52A8\u73B0\u6709\u529F\u80FD",
      autoFixScope: "manual"
    };
  }
  return {
    impact: "\u4EC5\u66F4\u65B0\u9875\u9762 <head> \u5143\u6570\u636E\u3001\u7ED3\u6784\u5316\u6807\u8BB0\u6216\u7AD9\u70B9\u9A8C\u8BC1/\u7EDF\u8BA1\u914D\u7F6E\uFF0C\u4E0D\u5F71\u54CD\u4E1A\u52A1\u529F\u80FD\u4E0E\u6837\u5F0F",
    autoFixScope: "head_meta_only"
  };
}
function mapSupplementalChecksToChinaSeo(supplementalChecks, pageUrl = "") {
  return supplementalChecks.map((item) => {
    const fixMeta = supplementalAutoFixMeta(item.key);
    if (item.status === "issue") {
      return {
        key: item.key,
        title: item.title,
        status: "warn",
        severity: "p1",
        summary: item.result,
        recommendation: item.recommendation,
        actionableIssues: [
          {
            rule: item.key,
            severity: "p1",
            source: "homepage",
            url: pageUrl,
            desc: item.result,
            fix: item.recommendation,
            impact: fixMeta.impact,
            autoFixScope: fixMeta.autoFixScope
          }
        ]
      };
    }
    if (item.status === "pass") {
      return {
        key: item.key,
        title: item.title,
        status: "pass",
        severity: "p1",
        summary: item.result
      };
    }
    if (item.status === "not_applicable" || item.status === "unknown") {
      return {
        key: item.key,
        title: item.title,
        status: "skipped",
        severity: "optional",
        summary: item.result
      };
    }
    return {
      key: item.key,
      title: item.title,
      status: "info",
      severity: "optional",
      summary: item.result,
      recommendation: item.recommendation,
      actionableIssues: [
        {
          rule: item.key,
          severity: "optional",
          source: "homepage",
          url: pageUrl,
          desc: item.result,
          fix: item.recommendation,
          impact: fixMeta.impact,
          autoFixScope: fixMeta.autoFixScope
        }
      ]
    };
  });
}

// src/website-audit.ts
var P0_WEBSITE_CHECK_KEYS = /* @__PURE__ */ new Set([
  "http_status",
  "https",
  "robots_read",
  "ai_crawlers",
  "indexing",
  "body_text",
  "js_dependency"
]);
var OPTIONAL_WEBSITE_CHECK_KEYS = /* @__PURE__ */ new Set([
  "llms",
  "ai_discovery",
  "open_graph",
  "author",
  "published_date",
  "modified_date"
]);
function classifyCheckSeverity(key) {
  if (P0_WEBSITE_CHECK_KEYS.has(key)) return "p0";
  if (OPTIONAL_WEBSITE_CHECK_KEYS.has(key)) return "optional";
  return "p1";
}
var HEAD_META_KEYS = /* @__PURE__ */ new Set([
  "indexing",
  "title",
  "description",
  "canonical",
  "open_graph",
  "twitter_card",
  "viewport",
  "lang",
  "json_ld",
  "organization_schema",
  "faq_schema",
  "published_date",
  "modified_date",
  "author",
  "SUBPAGE_NOINDEX",
  "SUBPAGE_NO_TITLE",
  "SUBPAGE_PLACEHOLDER_TITLE",
  "SUBPAGE_TITLE_TOO_LONG",
  "SUBPAGE_NO_DATE_UPDATE",
  "SUBPAGE_NO_DESC",
  "SUBPAGE_NO_CANONICAL",
  "SUBPAGE_NO_JSONLD"
]);
var SERVER_CONFIG_KEYS = /* @__PURE__ */ new Set([
  "http_status",
  "https",
  "robots_read",
  "ai_crawlers",
  "sitemap",
  "ssl_certificate",
  "redirect_chain",
  "SUBPAGE_HTTP_ERROR",
  "SUBPAGE_WAF_CHALLENGE",
  "SUBPAGE_UNREACHABLE"
]);
var MANIFEST_KEYS = /* @__PURE__ */ new Set(["llms", "ai_discovery", "sitemap"]);
function inferFixAndImpact(key, title, result2) {
  if (key === "indexing" || key === "SUBPAGE_NOINDEX") {
    return {
      fix: '\u79FB\u9664\u9875\u9762 <meta name="robots" content="noindex"> \u6216\u54CD\u5E94\u5934 X-Robots-Tag: noindex\uFF0C\u6539\u4E3A index,follow',
      impact: "\u4EC5\u66F4\u65B0\u9875\u9762\u7D22\u5F15\u6307\u4EE4\uFF0C\u4E0D\u5F71\u54CD\u73B0\u6709\u754C\u9762\u4E0E\u529F\u80FD",
      autoFixScope: "head_meta_only"
    };
  }
  if (key === "body_text" || key === "js_dependency" || key === "SUBPAGE_CSR_SHELL") {
    return {
      fix: "\u542F\u7528 SSR/SSG \u9884\u6E32\u67D3\uFF0C\u786E\u4FDD\u9996\u6B21 HTML \u54CD\u5E94\u76F4\u63A5\u8F93\u51FA\u6838\u5FC3\u4EA7\u54C1\u6B63\u6587\u4E0E\u95EE\u7B54\u6587\u672C",
      impact: "\u6D89\u53CA\u9875\u9762\u6E32\u67D3\u65B9\u5F0F\u6539\u9020\uFF0C\u9700\u56DE\u5F52\u524D\u7AEF\u4EA4\u4E92\u4E0E\u8DEF\u7531",
      autoFixScope: "dom_structure"
    };
  }
  if (key === "SUBPAGE_LARGE_IFRAME") {
    return {
      fix: "\u5C06\u6B63\u6587\u6539\u4E3A\u540C\u9875\u76F4\u51FA HTML DOM\uFF0C\u6216\u5728 iframe \u5916\u8865\u5145\u5B8C\u6574\u7B49\u4EF7\u6B63\u6587\uFF08<noscript> \u4E0D\u7B97\uFF09",
      impact: "\u6D89\u53CA\u9875\u9762 DOM \u7ED3\u6784\u8C03\u6574\uFF0C\u9700\u56DE\u5F52\u9875\u9762\u4E3B\u529F\u80FD",
      autoFixScope: "dom_structure"
    };
  }
  if (HEAD_META_KEYS.has(key)) {
    return {
      fix: `\u6309\u201C${title}\u201D\u8981\u6C42\u8865\u9F50\u6216\u4FEE\u6B63\u9875\u9762 <head> \u5BF9\u5E94\u6807\u7B7E\uFF08\u73B0\u72B6\uFF1A${result2}\uFF09`,
      impact: "\u4EC5\u66F4\u65B0 <head> \u5143\u6570\u636E\u6216\u7ED3\u6784\u5316\u6807\u8BB0\uFF0C\u4E0D\u5F71\u54CD\u73B0\u6709\u4E1A\u52A1\u529F\u80FD\u4E0E\u6837\u5F0F",
      autoFixScope: "head_meta_only"
    };
  }
  if (MANIFEST_KEYS.has(key)) {
    return {
      fix: `\u8865\u9F50\u6216\u66F4\u65B0\u7AD9\u70B9\u6839\u76EE\u5F55\u5BF9\u5E94\u53D1\u73B0\u6E05\u5355\u6587\u4EF6\uFF08\u73B0\u72B6\uFF1A${result2}\uFF09`,
      impact: "\u4EC5\u66F4\u65B0\u7AD9\u70B9\u9759\u6001\u6E05\u5355\u6587\u4EF6\uFF0C\u4E0D\u5F71\u54CD\u4E1A\u52A1\u4EE3\u7801",
      autoFixScope: "manifest_sync"
    };
  }
  if (SERVER_CONFIG_KEYS.has(key)) {
    return {
      fix: `\u6392\u67E5\u670D\u52A1\u5668/\u7F51\u5173/WAF \u6216 DNS \u914D\u7F6E\u5E76\u4FEE\u590D\u201C${title}\u201D\uFF08\u73B0\u72B6\uFF1A${result2}\uFF09`,
      impact: "\u6D89\u53CA\u670D\u52A1\u7AEF/\u7F51\u5173\u914D\u7F6E\uFF0C\u9700\u6309\u53D1\u5E03\u6D41\u7A0B\u9A8C\u8BC1\u540E\u751F\u6548",
      autoFixScope: "server_config"
    };
  }
  return {
    fix: `\u6309\u201C${title}\u201D\u68C0\u67E5\u9879\u8865\u9F50\u9875\u9762\u7ED3\u6784\u6216\u6587\u6848\uFF08\u73B0\u72B6\uFF1A${result2}\uFF09`,
    impact: "\u6D89\u53CA\u9875\u9762\u5185\u5BB9\u6216\u8BED\u4E49\u7ED3\u6784\u5FAE\u8C03\uFF0C\u4FEE\u6539\u540E\u5EFA\u8BAE\u590D\u8DD1\u4F53\u68C0\u6838\u9A8C",
    autoFixScope: "dom_structure"
  };
}
var PRIORITY_PATH_RULES = [
  { category: "\u4EF7\u683C\u4E0E\u65B9\u6848\u9875", pattern: /^\/(?:pricing|plans?|price|quote|jiage|baojia)(?:\/|$)/i, weight: 100 },
  { category: "\u6838\u5FC3\u4EA7\u54C1\u9875", pattern: /^\/(?:products?|features?|platform|solutions?|service|services|chanping|fangan)(?:\/|$)/i, weight: 90 },
  { category: "\u5E38\u89C1\u95EE\u9898\u9875", pattern: /^\/(?:faq|faqs|help|support|wenda)(?:\/|$)/i, weight: 85 },
  { category: "\u6587\u6863\u4E0E\u6307\u5357\u9875", pattern: /^\/(?:docs?|guide|guides|manual|wiki|geo-guide|resources)(?:\/|$)/i, weight: 80 },
  { category: "\u5173\u4E8E\u4E0E\u4E3B\u4F53\u9875", pattern: /^\/(?:about|company|team|contact|guanyu)(?:\/|$)/i, weight: 75 },
  { category: "\u6848\u4F8B\u4E0E\u8BC4\u6D4B\u9875", pattern: /^\/(?:cases?|customers?|stories|benchmarks?|compare|vs|blog|news|articles?)(?:\/|$)/i, weight: 70 }
];
var SKIP_EXTENSION_RE = /\.(?:png|jpe?g|gif|webp|svg|ico|css|js|mjs|map|woff2?|ttf|pdf|zip|tar|gz|mp4|mp3|xml|json|txt)$/i;
function normalizeInputUrl(raw) {
  const trimmed = raw.trim();
  if (!trimmed) throw new SafeHttpError("INVALID_URL", "\u8BF7\u63D0\u4F9B\u9700\u8981\u4F53\u68C0\u7684\u5B98\u7F51 URL");
  if (/^https?:\/\//i.test(trimmed)) return trimmed;
  return `https://${trimmed}`;
}
function extractSameOriginCandidateUrls(baseUrl, homepageHtml, sitemapXml) {
  const base = new URL(baseUrl);
  const homeNorm = `${base.origin}${base.pathname.replace(/\/+$/, "") || "/"}`;
  const candidates = /* @__PURE__ */ new Map();
  const consider2 = (rawHref, fromSitemap) => {
    try {
      const resolved = new URL(rawHref.trim(), base);
      if (resolved.origin !== base.origin) return;
      if (resolved.protocol !== "http:" && resolved.protocol !== "https:") return;
      resolved.hash = "";
      if (SKIP_EXTENSION_RE.test(resolved.pathname)) return;
      const normalized = `${resolved.origin}${resolved.pathname.replace(/\/+$/, "") || "/"}`;
      if (normalized === homeNorm) return;
      if (/^\/(?:login|signin|signup|register|logout|cart|checkout|admin|api|_next|static)\b/i.test(resolved.pathname)) {
        return;
      }
      let matchedCategory = "\u6838\u5FC3\u5B50\u9875";
      let weight = fromSitemap ? 35 : 40;
      for (const rule of PRIORITY_PATH_RULES) {
        if (rule.pattern.test(resolved.pathname)) {
          matchedCategory = rule.category;
          weight = rule.weight + (fromSitemap ? 2 : 0);
          break;
        }
      }
      const depth = resolved.pathname.split("/").filter(Boolean).length;
      if (depth > 3) weight -= 15;
      const prev = candidates.get(normalized);
      if (!prev || weight > prev.weight) {
        candidates.set(normalized, { url: normalized, category: matchedCategory, weight });
      }
    } catch {
    }
  };
  const homeSignals = inspectHtmlDocument(homepageHtml.slice(0, MAX_SCAN_HTML_BYTES));
  let scanned = 0;
  for (const anchor of homeSignals.anchors) {
    if (scanned >= 200) break;
    scanned += 1;
    const href = anchor.href.trim();
    if (href && !href.startsWith("#") && !/^mailto:|^tel:|^javascript:/i.test(href)) {
      consider2(href, false);
    }
  }
  if (sitemapXml) {
    const xmlSlice = sitemapXml.slice(0, 2e5);
    const locRe = /<loc>\s*([^<\s]{1,300})\s*<\/loc>/gi;
    let match;
    let locCount = 0;
    while ((match = locRe.exec(xmlSlice)) !== null && locCount < 150) {
      locCount += 1;
      if (match[1]) consider2(match[1], true);
    }
  }
  return [...candidates.values()].sort((a, b) => b.weight - a.weight || a.url.localeCompare(b.url));
}
async function auditSingleSubpage(target, options) {
  const issues = [];
  try {
    const res = await safeCliFetch(target.url, {
      allowLocalhost: options.allowLocalhost,
      timeoutMs: options.timeoutMs,
      maxBytes: MAX_SCAN_HTML_BYTES
    });
    const html = res.bodyText;
    const signals = inspectHtmlDocument(html);
    const xRobots = res.headers.get("x-robots-tag") ?? "";
    const metaRobots = getHtmlMetaContent(signals, "robots") ?? "";
    const noindex = /\bnoindex\b/i.test(`${xRobots} ${metaRobots}`);
    const accessChallenge = isSourceAccessChallenge(html);
    const textLength = signals.bodyText.length;
    const hasSpaRoot = /id\s*=\s*["'](?:root|app|__next|__nuxt)["']/i.test(html);
    const csrShellRisk = res.status >= 200 && res.status < 300 && !accessChallenge && textLength < 180 && (hasSpaRoot || html.length > 1500);
    const canonical = getHtmlCanonicalUrl(signals);
    const description = getHtmlMetaContent(signals, "description") ?? "";
    const h1 = signals.headings.find((h) => h.level === 1)?.text ?? "";
    const hasTitle = Boolean(signals.title && signals.title.trim().length >= 2);
    const hasDescription = description.trim().length >= 10;
    const hasH1 = h1.trim().length >= 2;
    const hasJsonLd = signals.jsonLdScripts.length > 0;
    if (res.status >= 400) {
      issues.push({ severity: "p0", code: "SUBPAGE_HTTP_ERROR", message: `\u9875\u9762\u8FD4\u56DE HTTP ${res.status}\uFF0CAI \u68C0\u7D22\u65E0\u6CD5\u8BFB\u53D6` });
    }
    if (accessChallenge) {
      issues.push({ severity: "p0", code: "SUBPAGE_WAF_CHALLENGE", message: "\u547D\u4E2D\u5B89\u5168\u9A8C\u8BC1\u6216\u4EBA\u673A\u6821\u9A8C\u9875\uFF0CAI \u65E0\u6CD5\u83B7\u53D6\u6B63\u6587" });
    }
    if (noindex) {
      issues.push({ severity: "p0", code: "SUBPAGE_NOINDEX", message: "\u68C0\u6D4B\u5230 noindex \u6807\u8BB0\uFF0C\u641C\u7D22\u5F15\u64CE\u4E0E AI \u7D22\u5F15\u5C06\u5FFD\u7565\u6B64\u9875" });
    }
    if (csrShellRisk) {
      issues.push({ severity: "p0", code: "SUBPAGE_CSR_SHELL", message: `\u76F4\u51FA\u6B63\u6587\u4EC5 ${textLength} \u5B57\u4E14\u542B\u524D\u7AEF\u6E32\u67D3\u58F3\u7279\u5F81\uFF0C\u7591\u4F3C\u7EAF\u5BA2\u6237\u7AEF\u6E32\u67D3\u7A7A\u58F3` });
    }
    const subIframe = inspectIframeUsage(html);
    if (res.status >= 200 && res.status < 300 && !accessChallenge && subIframe.largeCount > 0 && textLength < 240) {
      issues.push({
        severity: "p0",
        code: "SUBPAGE_LARGE_IFRAME",
        message: `\u68C0\u6D4B\u5230 ${subIframe.largeCount} \u4E2A\u5360\u636E\u4E3B\u89C6\u53E3\u7684\u5927\u5C3A\u5BF8 <iframe> \u4E14\u76F4\u51FA\u6B63\u6587\u4EC5 ${textLength} \u5B57\uFF0C\u767E\u5EA6\u4E0E AI \u65E0\u6CD5\u7D22\u5F15 iframe \u5185\u6B63\u6587`
      });
    }
    if (res.status >= 200 && res.status < 300 && !accessChallenge && !csrShellRisk) {
      if (!hasTitle) {
        issues.push({ severity: "p1", code: "SUBPAGE_NO_TITLE", message: "\u7F3A\u5C11\u6709\u6548\u9875\u9762\u6807\u9898\uFF08<title>\uFF09" });
      } else if (signals.title && isPlaceholderTitle(signals.title)) {
        issues.push({ severity: "p1", code: "SUBPAGE_PLACEHOLDER_TITLE", message: `\u5B50\u9875 <title> \u4E3A\u9ED8\u8BA4\u5360\u4F4D\u540D\uFF08\u201C${signals.title.trim()}\u201D\uFF09` });
      }
      if (!hasDescription) issues.push({ severity: "p1", code: "SUBPAGE_NO_DESC", message: "\u7F3A\u5C11\u9875\u9762\u6458\u8981\uFF08meta description\uFF09" });
      if (!hasH1) issues.push({ severity: "p1", code: "SUBPAGE_NO_H1", message: "\u7F3A\u5C11\u4E3B\u6807\u9898\uFF08<h1>\uFF09" });
      if (!canonical) issues.push({ severity: "optional", code: "SUBPAGE_NO_CANONICAL", message: "\u672A\u58F0\u660E canonical \u89C4\u8303\u94FE\u63A5" });
      if (!hasJsonLd) issues.push({ severity: "optional", code: "SUBPAGE_NO_JSONLD", message: "\u672A\u68C0\u6D4B\u5230 JSON-LD \u7ED3\u6784\u5316\u6570\u636E" });
      if (isChineseHtmlDocument(signals)) {
        const trimmedSubTitle = (signals.title ?? "").trim();
        const titleDisplayBytes = calculateTitleDisplayBytes(trimmedSubTitle);
        if (titleDisplayBytes > BAIDU_TITLE_MAX_DISPLAY_BYTES) {
          const eqCjk = (titleDisplayBytes / 2).toFixed(1);
          const isSevere = titleDisplayBytes > BAIDU_TITLE_SEVERE_DISPLAY_BYTES;
          issues.push({
            severity: "optional",
            code: "SUBPAGE_TITLE_TOO_LONG",
            message: isSevere ? `\u9875\u9762 <title> \u5BBD\u5EA6\u4E3A ${titleDisplayBytes} \u663E\u793A\u5B57\u8282\uFF08${trimmedSubTitle.length} \u5B57\u7B26\uFF0C\u7EA6 ${eqCjk} \u7B49\u6548\u6C49\u5B57\uFF0C\u8D85 72 \u5B57\u8282\uFF09\uFF0C\u684C\u9762\u4E0E\u79FB\u52A8\u7AEF\u5747\u6613\u622A\u65AD\u540E\u534A\u6BB5\u5356\u70B9\uFF08\u4E0D\u5F71\u54CD\u6536\u5F55\u4E0E\u6392\u540D\uFF0C\u4EC5\u5F71\u54CD\u70B9\u51FB\u7387\uFF09` : `\u9875\u9762 <title> \u5BBD\u5EA6\u4E3A ${titleDisplayBytes} \u663E\u793A\u5B57\u8282\uFF08${trimmedSubTitle.length} \u5B57\u7B26\uFF0C\u7EA6 ${eqCjk} \u7B49\u6548\u6C49\u5B57\uFF09\uFF0C\u684C\u9762\u5355\u884C\u53EF\u80FD\u88C1\u6389\u672B\u5C3E\u54C1\u724C\u540E\u7F00\uFF0C\u79FB\u52A8\u4E24\u884C\u901A\u5E38\u5B8C\u6574\uFF08\u4E0D\u5F71\u54CD\u6536\u5F55\u4E0E\u6392\u540D\uFF09`
          });
        }
        if (!getHtmlMetaContent(signals, "dateUpdate")) {
          issues.push({
            severity: "optional",
            code: "SUBPAGE_NO_DATE_UPDATE",
            message: '\u672A\u914D\u7F6E\u767E\u5EA6\u65F6\u95F4\u56E0\u5B50 <meta name="dateUpdate">'
          });
        }
      }
    }
    return {
      url: target.url,
      finalUrl: res.finalUrl,
      category: target.category,
      status: res.status,
      textLength,
      title: signals.title ?? null,
      hasDescription,
      hasH1,
      hasJsonLd,
      noindex,
      csrShellRisk,
      accessChallenge,
      issues
    };
  } catch (error) {
    const msg = error instanceof Error ? error.message : String(error);
    issues.push({ severity: "p0", code: "SUBPAGE_UNREACHABLE", message: `\u5B50\u9875\u8BBF\u95EE\u5931\u8D25\uFF1A${msg}` });
    return {
      url: target.url,
      finalUrl: target.url,
      category: target.category,
      status: null,
      textLength: 0,
      title: null,
      hasDescription: false,
      hasH1: false,
      hasJsonLd: false,
      noindex: false,
      csrShellRisk: false,
      accessChallenge: false,
      issues
    };
  }
}
async function runKeygeoWebsiteAudit(input) {
  const startedAt = Date.now();
  const requestedUrl = normalizeInputUrl(input.url);
  const allowLocalhost = Boolean(input.allowLocalhost);
  const timeoutMs = input.timeoutMs ?? 12e3;
  const maxPages = Math.max(1, Math.min(5, Math.floor(input.pages ?? 1)));
  await validateSafeTargetUrl(requestedUrl, { allowLocalhost });
  const cliCapture = async (url, userAgent = CLI_USER_AGENT) => {
    const res = await safeCliFetch(url, {
      allowLocalhost,
      timeoutMs,
      maxBytes: MAX_SCAN_HTML_BYTES,
      userAgent
    });
    const fakeResponse = new Response(res.bodyText, {
      status: res.status,
      headers: res.headers
    });
    return describePageResponse(fakeResponse, res.bodyText, res.finalUrl);
  };
  const cliResource = async (url) => {
    try {
      const res = await safeCliFetch(url, {
        allowLocalhost,
        timeoutMs: Math.min(timeoutMs, 8e3),
        method: "HEAD"
      });
      if (res.status === 405 || res.status === 501) {
        const getRes = await safeCliFetch(url, {
          allowLocalhost,
          timeoutMs: Math.min(timeoutMs, 8e3),
          maxBytes: 4096
        });
        return { url, status: getRes.status, reason: null };
      }
      return { url, status: res.status, reason: null };
    } catch (error) {
      return {
        url,
        status: null,
        reason: error instanceof Error ? error.message : "\u8D44\u6E90\u8BFB\u53D6\u5931\u8D25"
      };
    }
  };
  const snapshot = await collectWebsiteCheckSnapshot(requestedUrl, {
    probeTimeoutMs: timeoutMs,
    validate: (url) => validateSafeTargetUrl(url, { allowLocalhost }),
    capture: cliCapture,
    resource: cliResource,
    link: cliResource,
    ...allowLocalhost ? {
      certificate: async () => ({
        status: "unknown",
        validTo: null,
        reason: "\u672C\u5730\u5F00\u53D1\u5730\u5740\u4E0D\u9002\u7528\u516C\u7F51 HTTPS \u8BC1\u4E66\u6821\u9A8C"
      })
    } : {}
  });
  const checkedAt = (/* @__PURE__ */ new Date()).toISOString();
  const report = evaluateWebsiteCheck(snapshot, {
    checkedAt,
    durationMs: Date.now() - startedAt
  });
  const subpages = [];
  if (maxPages > 1 && snapshot.homepage.page && snapshot.homepage.page.status >= 200 && snapshot.homepage.page.status < 300) {
    const candidates = extractSameOriginCandidateUrls(
      snapshot.homepage.page.finalUrl || requestedUrl,
      snapshot.homepage.page.html,
      snapshot.sitemap.page?.html ?? ""
    ).slice(0, maxPages - 1);
    const concurrency = 3;
    for (let i = 0; i < candidates.length; i += concurrency) {
      const batch = candidates.slice(i, i + concurrency);
      const batchResults = await Promise.all(
        batch.map((target) => auditSingleSubpage(target, { allowLocalhost, timeoutMs }))
      );
      subpages.push(...batchResults);
    }
  }
  const p0Issues = [];
  const p1Issues = [];
  const optionalNotes = [];
  const actionableIssues = [];
  const effectiveFinalUrl = report.finalUrl ?? requestedUrl;
  const chinaSeoChecks = mapSupplementalChecksToChinaSeo(
    report.supplementalChecks ?? [],
    effectiveFinalUrl
  );
  if (snapshot.homepage.page && snapshot.homepage.page.status >= 200 && snapshot.homepage.page.status < 300) {
    const homeHtml = snapshot.homepage.page.html;
    const homeSignals = inspectHtmlDocument(homeHtml.slice(0, MAX_SCAN_HTML_BYTES));
    const homeTitle = (homeSignals.title ?? "").trim();
    if (homeTitle && isPlaceholderTitle(homeTitle)) {
      const desc = `\u9875\u9762 <title> \u4E3A\u9ED8\u8BA4\u5360\u4F4D\u540D\u6216\u7EAF\u6587\u4EF6\u540D\uFF08\u201C${homeTitle}\u201D\uFF09\uFF0C\u4F1A\u4E25\u91CD\u5F71\u54CD\u767E\u5EA6\u4E0E AI \u6458\u8981\u8BC6\u522B`;
      const fix = "\u5C06 <title> \u66FF\u6362\u4E3A\u5305\u542B\u300C\u6838\u5FC3\u4EA7\u54C1/\u670D\u52A1\u540D + \u54C1\u724C\u540D\u300D\u7684\u771F\u5B9E\u4E2D\u6587\u6807\u9898\uFF08\u2264 64 \u663E\u793A\u5B57\u8282\uFF0C\u7EA6 32 \u4E2A\u7B49\u6548\u6C49\u5B57\uFF0C\u6838\u5FC3\u8BCD\u524D\u7F6E\uFF09";
      p1Issues.push({
        key: "title_placeholder",
        title: "\u9875\u9762\u6807\u9898\u5360\u4F4D\u540D\u68C0\u67E5",
        result: `${desc}\u3002\u5EFA\u8BAE\uFF1A${fix}`,
        source: "homepage",
        url: effectiveFinalUrl
      });
      actionableIssues.push({
        rule: "title_placeholder",
        severity: "p1",
        source: "homepage",
        url: effectiveFinalUrl,
        desc,
        fix,
        impact: "\u4EC5\u66F4\u65B0 <head> \u4E2D\u7684 <title>\uFF0C\u4E0D\u5F71\u54CD\u9875\u9762\u529F\u80FD\u4E0E\u6837\u5F0F",
        autoFixScope: "head_meta_only"
      });
    }
    chinaSeoChecks.push(
      evaluateBaiduHtmlHygiene({
        html: homeHtml,
        pageUrl: effectiveFinalUrl,
        source: "homepage",
        existingSignals: homeSignals,
        skipDateUpdate: true
      })
    );
    chinaSeoChecks.push(evaluateWebmasterCoverage(homeHtml));
    if (subpages.length > 0) {
      const duplicateTitleIssues = evaluateDuplicatePageTitles([
        { url: effectiveFinalUrl, title: homeSignals.title ?? null },
        ...subpages.filter((sub) => sub.status !== null && sub.status >= 200 && sub.status < 300).map((sub) => ({ url: sub.finalUrl || sub.url, title: sub.title }))
      ]);
      for (const dup of duplicateTitleIssues) {
        p1Issues.push({
          key: dup.rule,
          title: "\u591A\u9875\u91CD\u590D\u6807\u9898\u68C0\u67E5",
          result: dup.desc,
          source: "subpage",
          url: dup.url
        });
        actionableIssues.push(dup);
      }
    }
  }
  for (const check of report.checks) {
    if (check.status !== "issue") continue;
    const severity = classifyCheckSeverity(check.key);
    const meta = inferFixAndImpact(check.key, check.title, check.result);
    if (severity === "p0") {
      if (allowLocalhost && check.key === "https" && effectiveFinalUrl.startsWith("http://")) {
        optionalNotes.push({ key: check.key, title: check.title, result: `${check.result}\uFF08\u672C\u5730\u8C03\u8BD5\u5FFD\u7565\uFF09` });
      } else {
        p0Issues.push({ key: check.key, title: check.title, result: check.result, source: "homepage", url: effectiveFinalUrl });
        actionableIssues.push({
          rule: check.key,
          severity: "p0",
          source: "homepage",
          url: effectiveFinalUrl,
          desc: `${check.title}\uFF1A${check.result}`,
          fix: meta.fix,
          impact: meta.impact,
          autoFixScope: meta.autoFixScope
        });
      }
    } else if (severity === "p1") {
      p1Issues.push({ key: check.key, title: check.title, result: check.result, source: "homepage", url: effectiveFinalUrl });
      actionableIssues.push({
        rule: check.key,
        severity: "p1",
        source: "homepage",
        url: effectiveFinalUrl,
        desc: `${check.title}\uFF1A${check.result}`,
        fix: meta.fix,
        impact: meta.impact,
        autoFixScope: meta.autoFixScope
      });
    } else {
      optionalNotes.push({ key: check.key, title: check.title, result: check.result });
      actionableIssues.push({
        rule: check.key,
        severity: "optional",
        source: "homepage",
        url: effectiveFinalUrl,
        desc: `${check.title}\uFF1A${check.result}`,
        fix: meta.fix,
        impact: meta.impact,
        autoFixScope: meta.autoFixScope
      });
    }
  }
  for (const sub of subpages) {
    for (const issue of sub.issues) {
      const subTitle = `${sub.category}\uFF08${new URL(sub.url).pathname}\uFF09`;
      const meta = inferFixAndImpact(issue.code, subTitle, issue.message);
      if (issue.severity === "p0") {
        p0Issues.push({ key: issue.code, title: subTitle, result: issue.message, source: "subpage", url: sub.url });
      } else if (issue.severity === "p1") {
        p1Issues.push({ key: issue.code, title: subTitle, result: issue.message, source: "subpage", url: sub.url });
      } else {
        optionalNotes.push({ key: issue.code, title: subTitle, result: issue.message });
      }
      actionableIssues.push({
        rule: issue.code.toLowerCase(),
        severity: issue.severity,
        source: "subpage",
        url: sub.url,
        desc: `${subTitle}\uFF1A${issue.message}`,
        fix: meta.fix,
        impact: meta.impact,
        autoFixScope: meta.autoFixScope
      });
    }
  }
  for (const item of chinaSeoChecks) {
    if (item.actionableIssues && item.actionableIssues.length > 0) {
      for (const act of item.actionableIssues) {
        const normalizedAct = {
          ...act,
          url: act.url || effectiveFinalUrl
        };
        actionableIssues.push(normalizedAct);
        if (normalizedAct.severity === "p0") {
          p0Issues.push({
            key: normalizedAct.rule,
            title: item.title,
            result: normalizedAct.desc,
            source: normalizedAct.source,
            url: normalizedAct.url
          });
        } else if (normalizedAct.severity === "p1") {
          p1Issues.push({
            key: normalizedAct.rule,
            title: item.title,
            result: `${normalizedAct.desc}\u3002\u5EFA\u8BAE\uFF1A${normalizedAct.fix}`,
            source: normalizedAct.source,
            url: normalizedAct.url
          });
        } else {
          optionalNotes.push({
            key: normalizedAct.rule,
            title: item.title,
            result: `${normalizedAct.desc}\uFF08${normalizedAct.fix}\uFF09`
          });
        }
      }
      continue;
    }
    if (item.status === "warn") {
      const detailText = item.recommendation ? `${item.summary}\u3002\u5EFA\u8BAE\uFF1A${item.recommendation}` : item.summary;
      if (item.severity === "p0") {
        p0Issues.push({ key: item.key, title: item.title, result: detailText, source: "homepage", url: effectiveFinalUrl });
      } else if (item.severity === "p1") {
        p1Issues.push({ key: item.key, title: item.title, result: detailText, source: "homepage", url: effectiveFinalUrl });
      } else {
        optionalNotes.push({ key: item.key, title: item.title, result: detailText });
      }
    } else if (item.status === "info" && item.recommendation) {
      optionalNotes.push({
        key: item.key,
        title: item.title,
        result: `${item.summary}\uFF08${item.recommendation}\uFF09`
      });
    }
  }
  return {
    mode: "url",
    requestedUrl,
    finalUrl: effectiveFinalUrl,
    checkedAt,
    durationMs: Date.now() - startedAt,
    totalChecks: WEBSITE_CHECK_TOTAL,
    counts: report.counts,
    p0Issues,
    p1Issues,
    optionalNotes,
    actionableIssues,
    report,
    chinaSeoChecks,
    subpages,
    hasP0: p0Issues.length > 0
  };
}
function runKeygeoLocalHtmlAudit(input) {
  const startedAt = Date.now();
  const resolvedPath = path3.resolve(input.filePath.trim());
  if (!existsSync2(resolvedPath)) {
    throw new KeygeoCliError({
      code: "FILE_NOT_FOUND",
      errClass: "user",
      message: `\u627E\u4E0D\u5230\u5F85\u68C0\u67E5\u7684\u672C\u5730 HTML \u6587\u4EF6\uFF1A${resolvedPath}`,
      hint: "\u8BF7\u786E\u8BA4\u6587\u4EF6\u8DEF\u5F84\u6B63\u786E\uFF08\u4F8B\u5982 ./dist/index.html\uFF09\uFF0C\u6216\u76F4\u63A5\u4F20\u5165\u7EBF\u4E0A URL \u6267\u884C\u5728\u7EBF\u4F53\u68C0\u3002"
    });
  }
  const rawHtml = readFileSync4(resolvedPath, "utf8");
  const truncated = Buffer.byteLength(rawHtml, "utf8") > MAX_SCAN_HTML_BYTES;
  const html = rawHtml.slice(0, MAX_SCAN_HTML_BYTES);
  const signals = inspectHtmlDocument(html);
  const canonicalUrl = getHtmlCanonicalUrl(signals);
  const effectiveUrl = input.baseUrl?.trim() || canonicalUrl || `file://${resolvedPath}`;
  const checkedAt = (/* @__PURE__ */ new Date()).toISOString();
  const p0Issues = [];
  const p1Issues = [];
  const optionalNotes = [];
  const actionableIssues = [];
  const pushIssue = (act, title2) => {
    actionableIssues.push(act);
    if (act.severity === "p0") {
      p0Issues.push({ key: act.rule, title: title2, result: act.desc, source: "local_file", url: act.url });
    } else if (act.severity === "p1") {
      p1Issues.push({ key: act.rule, title: title2, result: `${act.desc}\u3002\u5EFA\u8BAE\uFF1A${act.fix}`, source: "local_file", url: act.url });
    } else {
      optionalNotes.push({ key: act.rule, title: title2, result: `${act.desc}\uFF08${act.fix}\uFF09` });
    }
  };
  const metaRobots = getHtmlMetaContent(signals, "robots") ?? "";
  if (/\b(?:noindex|none)\b/i.test(metaRobots)) {
    pushIssue(
      {
        rule: "indexing",
        severity: "p0",
        source: "local_file",
        url: effectiveUrl,
        desc: `\u68C0\u6D4B\u5230 <meta name="robots" content="${metaRobots}">\uFF0C\u641C\u7D22\u5F15\u64CE\u4E0E AI \u7D22\u5F15\u5C06\u5FFD\u7565\u8BE5\u9875\u9762`,
        fix: '\u5C06 <meta name="robots"> \u6539\u4E3A content="index,follow" \u6216\u79FB\u9664 noindex/none',
        impact: "\u4EC5\u66F4\u65B0 <head> \u4E2D\u7684 robots meta \u6807\u7B7E\uFF0C\u4E0D\u5F71\u54CD\u9875\u9762\u529F\u80FD\u4E0E\u6837\u5F0F",
        autoFixScope: "head_meta_only"
      },
      "\u9875\u9762\u7D22\u5F15\u6307\u4EE4"
    );
  }
  const textLength = signals.bodyText.trim().length;
  const hasSpaRoot = /id\s*=\s*["'](?:root|app|__next|__nuxt)["']/i.test(html);
  const hasLargeIframe = inspectIframeUsage(html).largeCount > 0;
  if (!hasLargeIframe && textLength < 180 && (hasSpaRoot || html.length > 1500)) {
    pushIssue(
      {
        rule: "js_dependency",
        severity: "p0",
        source: "local_file",
        url: effectiveUrl,
        desc: `\u9759\u6001 HTML \u76F4\u51FA\u6B63\u6587\u4EC5 ${textLength} \u5B57\uFF0C\u7591\u4F3C\u7EAF\u5BA2\u6237\u7AEF JS \u6E32\u67D3\u7A7A\u58F3\uFF0C\u767E\u5EA6\u4E0E\u591A\u6570 AI \u722C\u866B\u65E0\u6CD5\u76F4\u63A5\u8BFB\u61C2\u9875\u9762`,
        fix: "\u542F\u7528 SSR/SSG \u9884\u6E32\u67D3\u6216\u5728\u9996\u5C4F\u76F4\u51FA\u5B8C\u6574\u6838\u5FC3\u6B63\u6587\u4E0E <a href> \u5B50\u94FE",
        impact: "\u6D89\u53CA\u9875\u9762\u6E32\u67D3\u67B6\u6784\u6216\u9996\u5C4F DOM \u8F93\u51FA\uFF0C\u4FEE\u6539\u540E\u9700\u56DE\u5F52\u524D\u7AEF\u529F\u80FD",
        autoFixScope: "dom_structure"
      },
      "\u6B63\u6587\u9759\u6001\u76F4\u51FA\u4E0E JS \u4F9D\u8D56"
    );
  }
  const title = (signals.title ?? "").trim();
  const description = (getHtmlMetaContent(signals, "description") ?? "").trim();
  const h1 = (signals.headings.find((h) => h.level === 1)?.text ?? "").trim();
  const viewport = (getHtmlMetaContent(signals, "viewport") ?? "").trim();
  if (!title) {
    pushIssue(
      {
        rule: "title_missing",
        severity: "p1",
        source: "local_file",
        url: effectiveUrl,
        desc: "\u7F3A\u5C11 <title> \u6807\u7B7E\uFF0C\u5F71\u54CD\u767E\u5EA6\u4E0E AI \u641C\u7D22\u6536\u5F55\u548C\u6807\u9898\u5C55\u73B0",
        fix: "\u5728 <head> \u4E2D\u8865\u5145 1 \u6761\u7B80\u6D01\u552F\u4E00\u7684 <title>\uFF08\u2264 64 \u663E\u793A\u5B57\u8282\uFF0C\u7EA6 32 \u4E2A\u7B49\u6548\u6C49\u5B57\uFF0C\u6838\u5FC3\u8BCD\u524D\u7F6E\uFF09",
        impact: "\u4EC5\u66F4\u65B0 <head> \u4E2D\u7684 <title>\uFF0C\u4E0D\u5F71\u54CD\u73B0\u6709\u529F\u80FD",
        autoFixScope: "head_meta_only"
      },
      "\u9875\u9762\u6807\u9898\uFF08<title>\uFF09"
    );
  }
  if (!description) {
    pushIssue(
      {
        rule: "description_missing",
        severity: "p1",
        source: "local_file",
        url: effectiveUrl,
        desc: '\u7F3A\u5C11 <meta name="description"> \u6458\u8981\u6807\u7B7E\uFF0C\u641C\u7D22\u7ED3\u679C\u5C06\u968F\u673A\u622A\u53D6\u6B63\u6587\u7247\u6BB5',
        fix: '\u5728 <head> \u8865\u5145 \u2264 200 \u5B57\u7684 <meta name="description">\uFF0C\u6E05\u6670\u6982\u62EC\u4EA7\u54C1/\u670D\u52A1\u4E3B\u65E8\u4E14\u907F\u514D\u4E0E <title> \u5B8C\u5168\u91CD\u590D',
        impact: "\u4EC5\u66F4\u65B0 <head> \u4E2D\u7684 description meta \u6807\u7B7E\uFF0C\u4E0D\u5F71\u54CD\u73B0\u6709\u529F\u80FD",
        autoFixScope: "head_meta_only"
      },
      "\u9875\u9762\u6458\u8981\uFF08meta description\uFF09"
    );
  } else if (title && description.toLowerCase() === title.toLowerCase()) {
    pushIssue(
      {
        rule: "description_duplicate_title",
        severity: "p1",
        source: "local_file",
        url: effectiveUrl,
        desc: '<meta name="description"> \u4E0E <title> \u5185\u5BB9\u5B8C\u5168\u91CD\u590D\uFF0C\u964D\u4F4E\u4E86\u6458\u8981\u4FE1\u606F\u589E\u91CF',
        fix: '\u6539\u5199 <meta name="description">\uFF0C\u8865\u5145\u6838\u5FC3\u5356\u70B9\u3001\u9002\u7528\u4EBA\u7FA4\u6216\u89E3\u51B3\u65B9\u6848\u800C\u975E\u7167\u6284\u6807\u9898',
        impact: "\u4EC5\u66F4\u65B0 <head> \u4E2D\u7684 description meta \u6807\u7B7E\uFF0C\u4E0D\u5F71\u54CD\u73B0\u6709\u529F\u80FD",
        autoFixScope: "head_meta_only"
      },
      "\u9875\u9762\u6458\u8981\uFF08meta description\uFF09"
    );
  }
  if (!h1) {
    pushIssue(
      {
        rule: "h1_missing",
        severity: "p1",
        source: "local_file",
        url: effectiveUrl,
        desc: "\u9875\u9762\u7F3A\u5C11 <h1> \u4E3B\u6807\u9898\uFF0C\u641C\u7D22\u5F15\u64CE\u4E0E AI \u96BE\u4EE5\u5FEB\u901F\u951A\u5B9A\u6838\u5FC3\u4E3B\u9898",
        fix: "\u5728\u9875\u9762\u4E3B\u4F53\u9876\u90E8\u589E\u52A0 1 \u4E2A\u6E05\u6670\u8868\u8FBE\u4E3B\u9898\u4E14\u5305\u542B\u6838\u5FC3\u8BCD\u7684 <h1>",
        impact: "\u5FAE\u8C03\u9996\u5C4F\u4E3B\u6807\u9898\u8BED\u4E49\u6807\u7B7E\uFF0C\u4E0D\u5F71\u54CD\u4E1A\u52A1\u903B\u8F91",
        autoFixScope: "dom_structure"
      },
      "\u4E3B\u6807\u9898\uFF08<h1>\uFF09"
    );
  }
  if (!viewport) {
    pushIssue(
      {
        rule: "viewport_missing",
        severity: "p1",
        source: "local_file",
        url: effectiveUrl,
        desc: '\u7F3A\u5C11\u79FB\u52A8\u7AEF <meta name="viewport"> \u58F0\u660E\uFF0C\u53EF\u80FD\u88AB\u5224\u4E3A\u79FB\u52A8\u7AEF\u9002\u914D\u4E0D\u826F',
        fix: '\u5728 <head> \u8865\u5145 <meta name="viewport" content="width=device-width, initial-scale=1">',
        impact: "\u4EC5\u5728 <head> \u65B0\u589E viewport meta \u6807\u7B7E\uFF0C\u8BF7\u987A\u5E26\u6838\u5BF9\u79FB\u52A8\u7AEF\u663E\u793A",
        autoFixScope: "head_meta_only"
      },
      "\u79FB\u52A8\u9002\u914D\u58F0\u660E\uFF08viewport\uFF09"
    );
  }
  if (!canonicalUrl) {
    pushIssue(
      {
        rule: "canonical_missing",
        severity: "p1",
        source: "local_file",
        url: effectiveUrl,
        desc: '\u672A\u58F0\u660E <link rel="canonical"> \u89C4\u8303\u7F51\u5740\uFF0C\u591A\u53C2\u6570\u6216\u955C\u50CF\u5165\u53E3\u6613\u5206\u6563\u6536\u5F55\u6743\u91CD',
        fix: '\u5728 <head> \u8865\u5145 <link rel="canonical" href="https://\u4F60\u7684\u89C4\u8303\u57DF\u540D/\u8DEF\u5F84">\uFF08\u5168\u5C0F\u5199\u3001\u65E0\u8FFD\u8E2A\u53C2\u6570\uFF09',
        impact: "\u4EC5\u5728 <head> \u65B0\u589E canonical \u6807\u7B7E\uFF0C\u4E0D\u5F71\u54CD\u529F\u80FD",
        autoFixScope: "head_meta_only"
      },
      "\u89C4\u8303\u94FE\u63A5\uFF08canonical\uFF09"
    );
  }
  if (signals.jsonLdScripts.length === 0) {
    pushIssue(
      {
        rule: "json_ld_missing",
        severity: "optional",
        source: "local_file",
        url: effectiveUrl,
        desc: "\u672A\u68C0\u6D4B\u5230 JSON-LD \u7ED3\u6784\u5316\u6570\u636E\uFF08Organization / WebApplication / WebPage / FAQPage\uFF09",
        fix: "\u5728 </head> \u524D\u8865\u5145\u5408\u6CD5 JSON-LD\uFF0C\u81F3\u5C11\u58F0\u660E @type\u3001name\u3001url \u4E0E description",
        impact: "\u4EC5\u5728 <head> \u65B0\u589E application/ld+json \u811A\u672C\uFF0C\u4E0D\u5F71\u54CD\u9875\u9762\u4EA4\u4E92\u4E0E\u6837\u5F0F",
        autoFixScope: "head_meta_only"
      },
      "\u7ED3\u6784\u5316\u6570\u636E\uFF08JSON-LD\uFF09"
    );
  }
  if (truncated) {
    optionalNotes.push({
      key: "local_html_truncated",
      title: "\u672C\u5730 HTML \u4F53\u79EF\u63D0\u793A",
      result: `\u539F\u6587\u4EF6\u8D85\u8FC7 ${MAX_SCAN_HTML_BYTES} \u5B57\u8282\uFF0C\u5DF2\u6309\u524D 512KB \u6267\u884C\u9759\u6001\u89C4\u5219\u68C0\u67E5`
    });
  }
  const chinaSeoChecks = [
    {
      key: "tls_baidu_rsa",
      title: "\u767E\u5EA6 HTTPS \u8BC1\u4E66\u517C\u5BB9\u6027\uFF08RSA vs ECDSA\uFF09",
      status: "skipped",
      severity: "optional",
      summary: "\u79BB\u7EBF\u672C\u5730\u6587\u4EF6\u6A21\u5F0F\u8DF3\u8FC7\u516C\u7F51 TLS \u8BC1\u4E66\u7B97\u6CD5\u63A2\u6D4B\uFF08\u90E8\u7F72\u540E\u8BF7\u5BF9\u7EBF\u4E0A URL \u590D\u8DD1 keygeo check\uFF09"
    },
    evaluateTdkAndKeywords(html, signals, { source: "local_file", url: effectiveUrl }),
    evaluateBaiduHtmlHygiene({
      html,
      pageUrl: input.baseUrl?.trim() || canonicalUrl || null,
      source: "local_file",
      existingSignals: signals
    }),
    evaluateWebmasterCoverage(html)
  ];
  for (const item of chinaSeoChecks) {
    if (!item.actionableIssues?.length) continue;
    for (const act of item.actionableIssues) {
      pushIssue({ ...act, url: act.url || effectiveUrl }, item.title);
    }
  }
  const issueCount = p0Issues.length + p1Issues.length;
  const passCount = Math.max(0, 10 - issueCount);
  const offlineReport = {
    rulesVersion: WEBSITE_CHECK_RULES_VERSION,
    requestedUrl: resolvedPath,
    finalUrl: effectiveUrl,
    checkedAt,
    durationMs: Date.now() - startedAt,
    scope: "\u672C\u5730 HTML \u79BB\u7EBF\u9759\u6001\u68C0\u67E5\uFF08\u96F6\u7F51\u7EDC\u8BF7\u6C42\uFF09",
    total: WEBSITE_CHECK_TOTAL,
    counts: {
      pass: passCount,
      issue: issueCount,
      info: optionalNotes.length,
      unknown: 0,
      not_applicable: Math.max(0, WEBSITE_CHECK_TOTAL - passCount - issueCount - optionalNotes.length)
    },
    groups: [],
    checks: []
  };
  return {
    mode: "file",
    requestedUrl: resolvedPath,
    finalUrl: effectiveUrl,
    checkedAt,
    durationMs: Date.now() - startedAt,
    totalChecks: WEBSITE_CHECK_TOTAL,
    counts: offlineReport.counts,
    p0Issues,
    p1Issues,
    optionalNotes,
    actionableIssues,
    report: offlineReport,
    chinaSeoChecks,
    subpages: [],
    hasP0: p0Issues.length > 0
  };
}
function formatWebsiteAuditText(audit2) {
  const modeLabel = audit2.mode === "file" ? "\u672C\u5730 HTML \u79BB\u7EBF\u9759\u6001\u4F53\u68C0\u62A5\u544A" : `\u5B98\u7F51 ${audit2.totalChecks} \u9879 AI \u53EF\u8BFB\u6027\u4F53\u68C0\u62A5\u544A`;
  const lines = [
    `KeyGEO ${modeLabel}`,
    `${audit2.mode === "file" ? "\u672C\u5730\u6587\u4EF6" : "\u76EE\u6807\u5730\u5740"}\uFF1A${audit2.mode === "file" ? audit2.requestedUrl : audit2.finalUrl}\uFF08\u8017\u65F6 ${audit2.durationMs} ms\uFF09`,
    ...audit2.mode === "file" && audit2.finalUrl !== `file://${audit2.requestedUrl}` ? [`\u89C4\u8303\u57FA\u51C6\uFF1A${audit2.finalUrl}`] : [],
    `\u6C47\u603B\uFF1A\u901A\u8FC7 ${audit2.counts.pass} \xB7 \u9700\u5173\u6CE8 ${audit2.counts.issue} \xB7 \u4FE1\u606F ${audit2.counts.info} \xB7 \u672A\u68C0\u51FA/\u4E0D\u9002\u7528 ${audit2.counts.unknown + audit2.counts.not_applicable}`,
    `\u98CE\u9669\u5206\u7EA7\uFF1AP0 \u5FC5\u6539\u786C\u4F24 ${audit2.p0Issues.length} \u9879 \xB7 P1 \u91CD\u8981\u4F18\u5316 ${audit2.p1Issues.length} \u9879 \xB7 \u9009\u914D\u53C2\u8003 ${audit2.optionalNotes.length} \u9879`,
    ""
  ];
  if (audit2.p0Issues.length > 0) {
    lines.push("\u3010P0 \u5FC5\u6539\u786C\u4F24\uFF08\u76F4\u63A5\u5F71\u54CD AI \u80FD\u5426\u6293\u53D6\u6216\u8BFB\u61C2\u9875\u9762\uFF09\u3011");
    for (const item of audit2.p0Issues) {
      lines.push(`  \u2717 [${item.key}] ${item.title}\uFF1A${item.result}`);
    }
    lines.push("");
  } else {
    lines.push("\u3010P0 \u5FC5\u6539\u786C\u4F24\u3011\u2713 \u65E0\u963B\u585E\u9879\uFF0C\u9996\u9875\u53CA\u5DF2\u62BD\u67E5\u6838\u5FC3\u9875\u9762\u5747\u53EF\u88AB AI \u6B63\u5E38\u6293\u53D6\u4E0E\u8BFB\u53D6\u3002");
    lines.push("");
  }
  if (audit2.p1Issues.length > 0) {
    lines.push("\u3010P1 \u91CD\u8981\u4F18\u5316\u5EFA\u8BAE\u3011");
    for (const item of audit2.p1Issues) {
      lines.push(`  ! [${item.key}] ${item.title}\uFF1A${item.result}`);
    }
    lines.push("");
  }
  if (audit2.optionalNotes.length > 0) {
    lines.push("\u3010\u9009\u914D\u53C2\u8003\u9879\uFF08\u6309\u9700\u5B8C\u5584\uFF0C\u975E\u5FC5\u987B\uFF09\u3011");
    for (const item of audit2.optionalNotes.slice(0, 8)) {
      lines.push(`  \xB7 [${item.key}] ${item.title}\uFF1A${item.result}`);
    }
    lines.push("");
  }
  if (audit2.chinaSeoChecks.length > 0) {
    lines.push("\u3010\u4E2D\u6587\u641C\u7D22\u5F15\u64CE\u4E0E\u8DE8\u5F15\u64CE\u4E13\u9879\u4F53\u68C0\u3011");
    for (const item of audit2.chinaSeoChecks) {
      const icon = item.status === "pass" ? "\u2713" : item.status === "warn" ? "!" : "\xB7";
      lines.push(`  ${icon} [${item.key}] ${item.title}\uFF1A${item.summary}`);
      if (item.status === "warn" && item.recommendation) {
        lines.push(`      \u2192 ${item.recommendation}`);
      }
    }
    lines.push("");
  }
  if (audit2.subpages.length > 0) {
    lines.push(`\u3010\u6838\u5FC3\u5B50\u9875\u62BD\u67E5\uFF08\u5171 ${audit2.subpages.length} \u9875\uFF09\u3011`);
    for (const sub of audit2.subpages) {
      const p0Count = sub.issues.filter((i) => i.severity === "p0").length;
      const badge = p0Count > 0 ? `\u2717 P0\xD7${p0Count}` : "\u2713 \u6B63\u5E38";
      lines.push(`  ${badge}  ${sub.category} ${sub.url}\uFF08HTTP ${sub.status ?? "ERR"}\uFF0C\u76F4\u51FA ${sub.textLength} \u5B57${sub.noindex ? "\uFF0C\u542B noindex" : ""}${sub.csrShellRisk ? "\uFF0C\u7591\u4F3C\u7A7A\u58F3" : ""}\uFF09`);
    }
    lines.push("");
  }
  lines.push("\u2014 \u7531\u9752\u79BE\u521B\u60F3 KeyGEO\uFF08\u4E0A\u6D77\u9752\u79BE\u521B\u60F3\u79D1\u6280\u6709\u9650\u516C\u53F8\uFF09\u5F00\u6E90 \xB7 \u60F3\u67E5\u770B\u8C46\u5305/DeepSeek/\u5143\u5B9D/Kimi/\u5C0F\u7EA2\u4E66\u70B9\u70B9\u4E0A\u7684\u771F\u5B9E\u54C1\u724C\u63A8\u8350\u8868\u73B0\u4E0E\u7ADE\u54C1\u5DEE\u8DDD\uFF0C\u53EF\u8BBF\u95EE https://www.keygeo.cn");
  return lines.join("\n");
}

// src/mcp-stdio.ts
var KEYGEO_CLI_VERSION = "0.3.1";
var MCP_TOOLS = [
  {
    name: "keygeo_check_website",
    description: "\u5BF9\u6307\u5B9A\u5B98\u7F51 URL \u6216\u672C\u5730\u9759\u6001 HTML \u6587\u4EF6\u6267\u884C\u4E2D\u6587 AI \u641C\u7D22 32 \u9879\u53EF\u8BFB\u6027\u4F53\u68C0\u4E0E\u767E\u5EA6 Spider \u89C4\u5219\u4E13\u9879\u8BCA\u65AD\uFF08\u542B\u5927 iframe \u963B\u65AD\u300164 \u5B57\u8282/\u5360\u4F4D/\u8DE8\u9875\u91CD\u590D\u6807\u9898\u3001URL \u89C4\u8303\u3001dateUpdate\u3001\u524D 1024 \u5B57\u8282 charset\u3001RSA TLS \u517C\u5BB9\u4E0E actionableIssues \u7ED3\u6784\u5316\u4FEE\u590D\u9879\uFF09\u3002\u7EAF\u672C\u5730\u8FD0\u884C\uFF0C\u65E0\u9700\u8D26\u53F7\u3002",
    inputSchema: {
      type: "object",
      properties: {
        url: { type: "string", description: "\u5F85\u4F53\u68C0\u5B98\u7F51 URL\uFF08\u5982 https://example.com\uFF0C\u4E0E filePath \u4E8C\u9009\u4E00\uFF09" },
        filePath: { type: "string", description: "\u53EF\u9009\uFF1A\u672C\u5730 HTML \u6587\u4EF6\u8DEF\u5F84\uFF08\u96F6\u7F51\u7EDC\u8BF7\u6C42\u79BB\u7EBF\u9759\u6001\u4F53\u68C0\uFF0C\u4E0E url \u4E8C\u9009\u4E00\uFF09" },
        baseUrl: { type: "string", description: "\u53EF\u9009\uFF1A\u914D\u5408 filePath \u6307\u5B9A\u89C4\u8303\u9875\u9762 URL\uFF0C\u7528\u4E8E\u68C0\u67E5 URL \u89C4\u8303\u4E0E\u7AD9\u5185\u76F8\u5BF9\u94FE\u63A5" },
        pages: { type: "number", description: "\u5728\u7EBF\u6A21\u5F0F\u62BD\u67E5\u9875\u6570\uFF081\u20135\uFF0C\u9ED8\u8BA4 1\uFF0C\u8BBE 5 \u540C\u6B65\u62BD\u67E5\u6700\u591A 4 \u4E2A\u6838\u5FC3\u5B50\u9875\u5E76\u67E5\u91CD\u6807\u9898\uFF09" },
        allowLocalhost: { type: "boolean", description: "\u662F\u5426\u5141\u8BB8\u8BBF\u95EE\u672C\u673A localhost/127.0.0.1 \u8C03\u8BD5\u5F00\u53D1\u670D\uFF08\u9ED8\u8BA4 false\uFF09" }
      },
      additionalProperties: false
    }
  },
  {
    name: "keygeo_extract_links",
    description: "\u56DE\u626B\u672C\u5730 HTML \u6587\u4EF6\u6216\u7EBF\u4E0A\u9875\u9762\u4E2D\u7684\u5168\u90E8 <a href> \u94FE\u63A5\uFF0C\u5206\u7C7B\u8F93\u51FA\u540C\u7AD9\u94FE\u63A5\uFF08sameSite\uFF09\u3001\u8DE8\u7AD9\u5916\u94FE\uFF08crossSite\uFF09\u4E0E\u4E0D\u89C4\u8303\u94FE\u63A5\uFF08\u542B\u5927\u5199\u8DEF\u5F84\u6216\u8FFD\u8E2A\u53C2\u6570\uFF09\uFF0C\u53EF\u9009\u5199\u51FA --out \u6E05\u5355\u6587\u4EF6\u3002",
    inputSchema: {
      type: "object",
      properties: {
        url: { type: "string", description: "\u7EBF\u4E0A\u9875\u9762 URL\uFF08\u4E0E filePath \u4E8C\u9009\u4E00\uFF09" },
        filePath: { type: "string", description: "\u672C\u5730 HTML \u6587\u4EF6\u8DEF\u5F84\uFF08\u4E0E url \u4E8C\u9009\u4E00\uFF09" },
        baseUrl: { type: "string", description: "\u53EF\u9009\uFF1A\u4E3A\u672C\u5730 HTML \u6307\u5B9A\u89C4\u8303\u57FA\u51C6 URL" },
        outFile: { type: "string", description: "\u53EF\u9009\uFF1A\u5C06\u540C\u7AD9\u94FE\u63A5\u6309\u884C\u5199\u5165\u6307\u5B9A\u6587\u4EF6" },
        allowLocalhost: { type: "boolean", description: "\u4EC5\u7528\u4E8E\u672C\u5730\u6D4B\u8BD5\u653E\u884C\u56DE\u73AF\u5730\u5740\uFF08\u9ED8\u8BA4 false\uFF09" }
      },
      additionalProperties: false
    }
  },
  {
    name: "keygeo_review_draft",
    description: "\u5BF9\u4E2D\u6587\u6280\u672F\u535A\u5BA2\u3001\u516C\u4F17\u53F7\u6216\u793E\u533A\u7A3F\u4EF6\u6267\u884C 13 \u9879\u9632\u62D2\u5BA1\u4E0E\u53EF\u5F15\u7528\u6027\u5EFA\u8BAE\u68C0\u67E5\uFF08\u6DB5\u76D6\u666E\u901A\u53F7\u9632\u5E7F\u544A\u98CE\u63A7\u3001\u4FE1\u606F\u589E\u76CA\u5BC6\u5EA6\u3001\u591A\u54C1\u724C\u6A2A\u8BC4\u8986\u76D6\u9762\u4E0E\u7EAF\u51C0\u5EA6\uFF09\u3002\u4EC5\u4F5C\u63D0\u793A\uFF0C\u4E0D\u963B\u65AD\u53D1\u5E03\u3002",
    inputSchema: {
      type: "object",
      properties: {
        brandName: { type: "string", description: "\u89C4\u8303\u54C1\u724C\u540D" },
        content: { type: "string", description: "\u5F85\u68C0\u67E5\u6B63\u6587\uFF08Markdown \u6216\u7EAF\u6587\u672C\uFF09" },
        title: { type: "string", description: "\u53EF\u9009\u6807\u9898" },
        platform: { type: "string", enum: ["general", "wechat", "xiaohongshu", "authority_media"] },
        accountIdentity: { type: "string", enum: ["owned_site", "official_verified", "community_personal", "partner_media"] },
        requireMultiBrandCompare: { type: "boolean", description: "\u662F\u5426\u4E3A\u591A\u65B9\u6848\u5BF9\u6BD4\u6A2A\u8BC4\u6587\u7AE0" },
        siteUrl: { type: "string", description: "\u53EF\u9009\u5B98\u7F51 URL\uFF08\u7528\u4E8E\u6821\u9A8C JSON-LD sameAs \u81EA\u6307\uFF09" },
        searchQueries: { type: "array", items: { type: "string" }, description: "\u53EF\u9009\u76EE\u6807\u68C0\u7D22\u8BCD" },
        mustIncludeEvidence: { type: "array", items: { type: "string" }, description: "\u53EF\u9009\u5FC5\u5199\u786C\u6838\u4F9D\u636E\u5217\u8868" }
      },
      required: ["brandName", "content"],
      additionalProperties: false
    }
  },
  {
    name: "keygeo_analyze_logs",
    description: "\u6D41\u5F0F\u5206\u6790 Nginx/Apache Combined \u6216 Cloudflare JSON \u8BBF\u95EE\u65E5\u5FD7\uFF0C\u62C6\u5206 AI \u5B9E\u65F6\u68C0\u7D22\u722C\u866B\uFF08\u9AD8\u4EAE 403/429 WAF \u8BEF\u6740\uFF09\u3001\u5BF9\u8BDD\u5373\u65F6\u8BBF\u95EE\u3001\u7EAF\u8BAD\u7EC3\u722C\u866B\u4E0E\u771F\u5B9E AI \u5E73\u53F0\u5F15\u6D41\uFF08AI Referrer\uFF09\u3002",
    inputSchema: {
      type: "object",
      properties: {
        filePath: { type: "string", description: "\u672C\u5730\u65E5\u5FD7\u6587\u4EF6\u8DEF\u5F84" },
        topN: { type: "number", description: "\u70ED\u95E8\u8DEF\u5F84\u4E0E\u843D\u5730\u9875\u5C55\u793A\u6761\u6570\uFF081\u201350\uFF0C\u9ED8\u8BA4 10\uFF09" }
      },
      required: ["filePath"],
      additionalProperties: false
    }
  },
  {
    name: "keygeo_push_urls",
    description: "\u4ECE\u672C\u5730\u6216\u8FDC\u7AEF sitemap.xml\uFF08\u6216 URL \u5217\u8868\uFF09\u6821\u9A8C\u540C\u6E90\u89C4\u8303\u94FE\u63A5\uFF0C\u4E00\u952E\u63A8\u9001\u81F3 IndexNow\uFF08Bing/ChatGPT Search\uFF09\u4E0E\u767E\u5EA6\u666E\u901A\u6536\u5F55 API\u3002\u9ED8\u8BA4 submit=false \u4EC5 dry-run \u9884\u89C8\uFF0C\u767E\u5EA6 token \u81EA\u52A8\u8131\u654F\u4E0D\u56DE\u663E\u3002",
    inputSchema: {
      type: "object",
      properties: {
        sitemap: { type: "string", description: "\u8FDC\u7AEF sitemap.xml URL \u6216\u672C\u5730\u6587\u4EF6\u8DEF\u5F84" },
        urls: { type: "array", items: { type: "string" }, description: "\u53EF\u9009\u76F4\u63A5\u4F20\u5165\u5F85\u63A8\u9001 URL \u5217\u8868" },
        indexnow: { type: "boolean", description: "\u662F\u5426\u63A8\u9001 IndexNow\uFF08\u8BFB\u53D6 indexnowKey \u6216 INDEXNOW_KEY\uFF09" },
        indexnowKey: { type: "string", description: "\u53EF\u9009 IndexNow key" },
        baidu: { type: "boolean", description: "\u662F\u5426\u63A8\u9001\u767E\u5EA6\u666E\u901A\u6536\u5F55 API\uFF08\u8BFB\u53D6 baiduToken \u6216 BAIDU_PUSH_TOKEN\uFF09" },
        baiduToken: { type: "string", description: "\u53EF\u9009\u767E\u5EA6\u63A8\u9001 token\uFF08\u8F93\u51FA\u81EA\u52A8\u8131\u654F\uFF09" },
        submit: { type: "boolean", description: "\u662F\u5426\u53D1\u8D77\u771F\u5B9E POST\uFF08\u9ED8\u8BA4 false\uFF0C\u4EC5 dry-run\uFF09" },
        allowLocalhost: { type: "boolean", description: "\u4EC5\u7528\u4E8E\u672C\u5730\u6D4B\u8BD5\u653E\u884C\u56DE\u73AF sitemap\uFF08\u9ED8\u8BA4 false\uFF09" }
      },
      additionalProperties: false
    }
  }
];
async function handleLocalMcpMessage(msg) {
  const id = msg.id ?? null;
  const method = msg.method ?? "";
  if (method.startsWith("notifications/")) {
    return null;
  }
  if (method === "initialize") {
    const requestedVersion = typeof msg.params?.protocolVersion === "string" ? msg.params.protocolVersion : "2024-11-05";
    return {
      jsonrpc: "2.0",
      id,
      result: {
        protocolVersion: requestedVersion,
        capabilities: { tools: {} },
        serverInfo: {
          name: "keygeo-cli-local",
          version: KEYGEO_CLI_VERSION
        }
      }
    };
  }
  if (method === "ping") {
    return { jsonrpc: "2.0", id, result: {} };
  }
  if (method === "tools/list") {
    return {
      jsonrpc: "2.0",
      id,
      result: { tools: MCP_TOOLS }
    };
  }
  if (method === "tools/call") {
    const name = typeof msg.params?.name === "string" ? msg.params.name : "";
    const args = msg.params?.arguments && typeof msg.params.arguments === "object" ? msg.params.arguments : {};
    try {
      if (name === "keygeo_check_website") {
        const url = typeof args.url === "string" ? args.url.trim() : "";
        const filePath = typeof args.filePath === "string" ? args.filePath.trim() : "";
        const baseUrl = typeof args.baseUrl === "string" ? args.baseUrl.trim() : void 0;
        if (url && filePath) {
          throw new KeygeoCliError({
            code: "INVALID_ARGS",
            errClass: "user",
            message: "url \u4E0E filePath \u4E0D\u80FD\u540C\u65F6\u4F20\u5165",
            hint: "\u5728\u7EBF\u4F53\u68C0\u4F20 url\uFF1B\u79BB\u7EBF\u9759\u6001\u6587\u4EF6\u4F53\u68C0\u4F20 filePath\uFF08\u53EF\u9009\u914D baseUrl\uFF09\u3002"
          });
        }
        if (!url && !filePath) {
          throw new KeygeoCliError({
            code: "INVALID_ARGS",
            errClass: "user",
            message: "\u7F3A\u5C11\u5FC5\u586B\u53C2\u6570 url \u6216 filePath",
            hint: "\u8BF7\u4F20\u5165\u5F85\u4F53\u68C0\u7684\u5B98\u7F51 url \u6216\u672C\u5730 HTML \u6587\u4EF6\u8DEF\u5F84 filePath\u3002"
          });
        }
        const audit2 = filePath ? runKeygeoLocalHtmlAudit({ filePath, baseUrl }) : await runKeygeoWebsiteAudit({
          url,
          pages: typeof args.pages === "number" ? args.pages : 1,
          allowLocalhost: args.allowLocalhost === true
        });
        return {
          jsonrpc: "2.0",
          id,
          result: {
            content: [
              { type: "text", text: formatWebsiteAuditText(audit2) },
              { type: "text", text: JSON.stringify(audit2) }
            ]
          }
        };
      }
      if (name === "keygeo_extract_links") {
        const url = typeof args.url === "string" ? args.url.trim() : "";
        const filePath = typeof args.filePath === "string" ? args.filePath.trim() : "";
        if (url && filePath) {
          throw new KeygeoCliError({
            code: "INVALID_ARGS",
            errClass: "user",
            message: "url \u4E0E filePath \u4E0D\u80FD\u540C\u65F6\u4F20\u5165",
            hint: "\u626B\u63CF\u7EBF\u4E0A\u9875\u9762\u4F20 url\uFF1B\u626B\u63CF\u672C\u5730 HTML \u6587\u4EF6\u4F20 filePath\uFF08\u53EF\u9009\u914D baseUrl\uFF09\u3002"
          });
        }
        const target = filePath || url;
        if (!target) {
          throw new KeygeoCliError({
            code: "INVALID_ARGS",
            errClass: "user",
            message: "\u7F3A\u5C11\u5FC5\u586B\u53C2\u6570 url \u6216 filePath",
            hint: "\u8BF7\u4F20\u5165\u5F85\u56DE\u626B\u5B50\u94FE\u7684 url \u6216 filePath\u3002"
          });
        }
        const result2 = await runKeygeoLinksScan({
          target,
          baseUrl: typeof args.baseUrl === "string" ? args.baseUrl : void 0,
          outFile: typeof args.outFile === "string" ? args.outFile : void 0,
          allowLocalhost: args.allowLocalhost === true
        });
        return {
          jsonrpc: "2.0",
          id,
          result: {
            content: [
              { type: "text", text: formatLinksScanText(result2) },
              { type: "text", text: JSON.stringify(result2) }
            ]
          }
        };
      }
      if (name === "keygeo_review_draft") {
        const brandName = typeof args.brandName === "string" ? args.brandName.trim() : "";
        const content = typeof args.content === "string" ? args.content : "";
        if (!brandName || !content.trim()) {
          throw new KeygeoCliError({
            code: "INVALID_ARGS",
            errClass: "user",
            message: "\u7F3A\u5C11\u5FC5\u586B\u53C2\u6570 brandName \u6216 content",
            hint: "\u8BF7\u4F20\u5165\u89C4\u8303\u54C1\u724C\u540D brandName \u4E0E\u5F85\u68C0\u67E5\u7A3F\u4EF6\u6B63\u6587 content\u3002"
          });
        }
        const asStrings = (v) => Array.isArray(v) ? v.filter((item) => typeof item === "string" && item.trim().length > 0) : void 0;
        const review = reviewGeoDraftContent({
          brandName,
          content,
          ...typeof args.title === "string" && args.title.trim() ? { title: args.title.trim() } : {},
          ...typeof args.platform === "string" ? { platform: args.platform } : {},
          ...typeof args.accountIdentity === "string" ? { accountIdentity: args.accountIdentity } : {},
          ...typeof args.requireMultiBrandCompare === "boolean" ? { requireMultiBrandCompare: args.requireMultiBrandCompare, expectBoundary: args.requireMultiBrandCompare } : {},
          ...typeof args.siteUrl === "string" && args.siteUrl.trim() ? { siteUrl: args.siteUrl.trim() } : {},
          ...asStrings(args.searchQueries) ? { searchQueries: asStrings(args.searchQueries) } : {},
          ...asStrings(args.mustIncludeEvidence) ? { mustIncludeEvidence: asStrings(args.mustIncludeEvidence) } : {}
        });
        return {
          jsonrpc: "2.0",
          id,
          result: {
            content: [
              { type: "text", text: formatDraftReviewText({ label: typeof args.title === "string" ? args.title : "\u8349\u7A3F", brandName, review }) },
              { type: "text", text: JSON.stringify(review) }
            ]
          }
        };
      }
      if (name === "keygeo_analyze_logs") {
        const filePath = typeof args.filePath === "string" ? args.filePath.trim() : "";
        if (!filePath) {
          throw new KeygeoCliError({
            code: "INVALID_ARGS",
            errClass: "user",
            message: "\u7F3A\u5C11\u5FC5\u586B\u53C2\u6570 filePath",
            hint: "\u8BF7\u4F20\u5165\u672C\u5730 Nginx / Cloudflare \u65E5\u5FD7\u6587\u4EF6\u8DEF\u5F84\u3002"
          });
        }
        const topN = typeof args.topN === "number" ? args.topN : 10;
        const report = await analyzeLogFile(filePath, { topN });
        return {
          jsonrpc: "2.0",
          id,
          result: {
            content: [
              { type: "text", text: formatLogAnalysisText(report) },
              { type: "text", text: JSON.stringify(report) }
            ]
          }
        };
      }
      if (name === "keygeo_push_urls") {
        const sitemap = typeof args.sitemap === "string" ? args.sitemap.trim() : void 0;
        const urls = Array.isArray(args.urls) ? args.urls.filter((item) => typeof item === "string" && item.trim().length > 0) : void 0;
        if (!sitemap && (!urls || urls.length === 0)) {
          throw new KeygeoCliError({
            code: "INVALID_ARGS",
            errClass: "user",
            message: "\u7F3A\u5C11 sitemap \u6216 urls \u53C2\u6570",
            hint: "\u8BF7\u4F20\u5165\u672C\u5730/\u8FDC\u7AEF sitemap.xml \u6216\u5F85\u63A8\u9001 urls \u5217\u8868\u3002"
          });
        }
        const report = await runSearchEnginePush({
          sitemap,
          urls,
          indexnow: args.indexnow === true,
          indexnowKey: typeof args.indexnowKey === "string" ? args.indexnowKey : void 0,
          baidu: args.baidu === true,
          baiduToken: typeof args.baiduToken === "string" ? args.baiduToken : void 0,
          submit: args.submit === true,
          allowLocalhost: args.allowLocalhost === true
        });
        return {
          jsonrpc: "2.0",
          id,
          result: {
            content: [
              { type: "text", text: formatSearchPushText(report) },
              { type: "text", text: JSON.stringify(report) }
            ]
          }
        };
      }
      return {
        jsonrpc: "2.0",
        id,
        error: { code: -32601, message: `\u672A\u77E5\u5DE5\u5177\uFF1A${name}` }
      };
    } catch (error) {
      const structured = classifyCliError(error);
      return {
        jsonrpc: "2.0",
        id,
        result: {
          isError: true,
          content: [
            { type: "text", text: formatCliErrorText(structured) },
            { type: "text", text: formatCliErrorJson(structured) }
          ]
        }
      };
    }
  }
  return {
    jsonrpc: "2.0",
    id,
    error: { code: -32601, message: `\u4E0D\u652F\u6301\u7684 MCP \u65B9\u6CD5\uFF1A${method}` }
  };
}
async function runLocalMcpStdioServer() {
  const rl = createInterface2({ input: process.stdin, crlfDelay: Infinity });
  for await (const line of rl) {
    const trimmed = line.trim();
    if (!trimmed) continue;
    let parsed;
    try {
      parsed = JSON.parse(trimmed);
    } catch {
      process.stdout.write(`${JSON.stringify({ jsonrpc: "2.0", id: null, error: { code: -32700, message: "Parse error" } })}
`);
      continue;
    }
    const response = await handleLocalMcpMessage(parsed);
    if (response) {
      process.stdout.write(`${JSON.stringify(response)}
`);
    }
  }
}

// src/skill-prompt.ts
var KEYGEO_GITHUB_REPO_URL = "https://github.com/wanshan9000/keygeo-cli";
var KEYGEO_SKILL_ZIP_URL = "https://www.keygeo.cn/downloads/keygeo-skill.zip";
function buildKeygeoSkillInstallPrompt() {
  const prompt = [
    "\u4F60\u9700\u8981\u5728\u5F53\u524D\u5DE5\u4F5C\u533A\u5B89\u88C5\u5E76\u4F7F\u7528\u300CKeyGEO \u672C\u5730 GEO \u68C0\u67E5 Skill\u300D\uFF08keygeo\uFF09\uFF0C\u5E2E\u6211\u68C0\u67E5\u7F51\u7AD9\u5728\u767E\u5EA6\u3001\u8C46\u5305\u3001DeepSeek\u3001\u817E\u8BAF\u5143\u5B9D\u3001Kimi\u3001Google \u7B49 AI \u4E0E\u641C\u7D22\u5F15\u64CE\u4E2D\u7684\u53EF\u8BFB\u6027\uFF0C\u5E76\u6309\u786E\u8BA4\u534F\u8BAE\u5B89\u5168\u4FEE\u590D\u95EE\u9898\u3002",
    "",
    "1. \u83B7\u53D6\u5F00\u6E90 Skill \u5305\uFF08\u4E8C\u9009\u4E00\uFF0C\u63A8\u8350\u56FD\u5185\u76F4\u94FE\uFF09\uFF1A",
    `   - \u56FD\u5185\u76F4\u94FE\uFF08\u514D\u4EE3\u7406\uFF09\uFF1A\u4E0B\u8F7D ${KEYGEO_SKILL_ZIP_URL} \u5E76\u89E3\u538B\uFF1B`,
    `   - GitHub \u5F00\u6E90\u4ED3\u5E93\uFF1A${KEYGEO_GITHUB_REPO_URL}`,
    "2. \u5C06\u89E3\u538B\u540E\u7684 keygeo \u76EE\u5F55\u653E\u5230\u5F53\u524D\u5DE5\u4F5C\u533A\u7684 Agent Skill \u76EE\u5F55\uFF1A",
    "   - Claude Code / Cursor \u2192 .claude/skills/keygeo/",
    "   - Codex \u2192 .codex/skills/keygeo/",
    "   - Antigravity \u2192 .agents/skills/keygeo/",
    "   - \u5176\u4ED6 Agent \u2192 \u5BF9\u5E94 skills \u76EE\u5F55\uFF08\u4E0D\u786E\u5B9A\u65F6\u653E .skills/keygeo/\uFF09",
    "   \u786E\u8BA4\u5B58\u5728 <skills\u76EE\u5F55>/keygeo/SKILL.md \u4E0E <skills\u76EE\u5F55>/keygeo/dist/cli.mjs\u3002",
    "3. \u9605\u8BFB <skills\u76EE\u5F55>/keygeo/SKILL.md \u540E\u8FD0\u884C\uFF08\u8981\u6C42 Node.js >= 20\uFF09\uFF1A",
    "   - \u7EBF\u4E0A\u4F53\u68C0\uFF1Anode <skills\u76EE\u5F55>/keygeo/dist/cli.mjs check <\u5B98\u7F51URL> --pages 5",
    "   - \u672C\u5730\u9759\u6001\u9875\u4F53\u68C0\uFF1Anode <skills\u76EE\u5F55>/keygeo/dist/cli.mjs check --file ./dist/index.html --base <\u5B98\u7F51URL>",
    "   - \u5B50\u94FE\u56DE\u626B\uFF1Anode <skills\u76EE\u5F55>/keygeo/dist/cli.mjs links ./dist/index.html --base <\u5B98\u7F51URL> --out ./urls.txt",
    "   - \u591A\u5F15\u64CE\u63A8\u9001\u9884\u89C8\uFF1Anode <skills\u76EE\u5F55>/keygeo/dist/cli.mjs push ./sitemap.xml --indexnow --baidu",
    "4. \u4FEE\u6539\u4EE3\u7801\u524D\uFF0C\u5FC5\u987B\u5148\u6309 actionableIssues \u5217\u51FA\u6BCF\u9879\u7684\u300C\u95EE\u9898 / \u5EFA\u8BAE\u6539\u6CD5 / \u6539\u52A8\u5F71\u54CD\u300D\u5E76\u7B49\u6211\u786E\u8BA4\uFF08head_meta_only \u7C7B\u6539\u52A8\u4E25\u7981\u78B0\u4E1A\u52A1\u903B\u8F91\u548C\u6837\u5F0F\uFF09\uFF1B\u6539\u5B8C\u91CD\u8DD1 check \u6838\u9A8C\u6E05\u96F6\uFF1B\u63A8\u9001\u9ED8\u8BA4 dry-run\uFF0C\u672A\u7ECF\u6211\u786E\u8BA4\u4E0D\u8981\u4F20 --submit\u3002"
  ].join("\n");
  return {
    skillName: "keygeo",
    githubRepoUrl: KEYGEO_GITHUB_REPO_URL,
    zipDownloadUrl: KEYGEO_SKILL_ZIP_URL,
    prompt
  };
}

// src/cli.ts
function printHelp() {
  console.log(`KeyGEO CLI v${KEYGEO_CLI_VERSION} \u2014 \u4E2D\u6587 AI \u641C\u7D22\u4F18\u5316\uFF08GEO\uFF09\u672C\u5730\u5F00\u6E90\u68C0\u67E5\u5DE5\u5177\u5305
\u7531\u9752\u79BE\u521B\u60F3 KeyGEO\uFF08\u4E0A\u6D77\u9752\u79BE\u521B\u60F3\u79D1\u6280\u6709\u9650\u516C\u53F8\uFF09\u5F00\u6E90 \xB7 MIT License \xB7 https://www.keygeo.cn

\u7528\u6CD5\uFF1A
  keygeo check <url> [\u9009\u9879]          \u5B98\u7F51 32 \u9879 AI \u53EF\u8BFB\u6027 + \u767E\u5EA6 TLS / HTML \u89C4\u8303 / TDK / AI \u6E05\u5355\u6F02\u79FB\u4F53\u68C0
  keygeo check --file <html\u8DEF\u5F84>     \u79BB\u7EBF\u5355\u6587\u4EF6\u9759\u6001 HTML \u4F53\u68C0\uFF08\u96F6\u7F51\u7EDC\u8BF7\u6C42\uFF0C\u652F\u6301 --base \u89C4\u8303\u57FA\u51C6\u5730\u5740\uFF09
  keygeo links <file|url> [\u9009\u9879]     \u9875\u9762\u5B50\u94FE\u56DE\u626B\uFF08\u5206\u7C7B\u540C\u7AD9/\u8DE8\u7AD9/\u4E0D\u89C4\u8303\u94FE\u63A5\uFF0C\u652F\u6301 --out \u5BFC\u51FA\u6E05\u5355\uFF09
  keygeo push <sitemap> [\u9009\u9879]       \u4E00\u952E\u63A8\u9001 IndexNow\uFF08Bing/ChatGPT Search\uFF09+ \u767E\u5EA6\u666E\u901A\u6536\u5F55 API\uFF08\u9ED8\u8BA4 dry-run\uFF09
  keygeo review <file.md> [\u9009\u9879]     \u4E2D\u6587\u793E\u533A 13 \u9879\u9632\u62D2\u5BA1\u4E0E\u53EF\u5F15\u7528\u6027\u6210\u7A3F\u68C0\u67E5
  keygeo logs <access.log> [\u9009\u9879]    \u6D41\u5F0F\u5206\u6790 Nginx / Cloudflare AI \u722C\u866B\u4E0E AI \u5F15\u6D41\u65E5\u5FD7
  keygeo skill-prompt [--json]       \u8F93\u51FA\u4E00\u952E\u590D\u5236\u7684 Coding Agent Skill \u5B89\u88C5\u4E0E\u4F7F\u7528\u6307\u4EE4
  keygeo mcp                         \u542F\u52A8\u672C\u5730\u96F6\u914D\u7F6E stdio MCP Server\uFF08\u9002\u914D Claude Code / Cursor / Codex\uFF09

\u5E38\u7528\u9009\u9879\uFF1A
  check:
    --file <path>                    \u79BB\u7EBF\u68C0\u67E5\u672C\u5730 HTML \u6587\u4EF6\uFF08\u4E0E <url> \u4E8C\u9009\u4E00\uFF0C\u96F6\u7F51\u7EDC\u8BF7\u6C42\uFF09
    --base <url>                     \u53EF\u9009\uFF1A\u914D\u5408 --file \u6307\u5B9A\u89C4\u8303\u9875\u9762 URL\uFF0C\u7528\u4E8E\u6838\u67E5 URL \u89C4\u8303\u4E0E\u7AD9\u5185\u76F8\u5BF9\u94FE\u63A5
    --pages <1..5>                   \u5728\u7EBF\u6A21\u5F0F\u62BD\u67E5\u9875\u6570\uFF08\u9ED8\u8BA4 1\uFF1B\u8BBE 5 \u65F6\u81EA\u52A8\u62BD\u67E5\u6700\u591A 4 \u4E2A\u6838\u5FC3\u5B50\u9875\u5E76\u67E5\u91CD\u6807\u9898\uFF09
    --allow-localhost                \u663E\u5F0F\u5141\u8BB8\u68C0\u67E5\u672C\u673A localhost / 127.0.0.1 \u5F00\u53D1\u670D\uFF08\u9ED8\u8BA4\u62D2\u7EDD\u9632 SSRF\uFF09
    --fail-on p0                     \u82E5\u5B58\u5728 P0 \u5FC5\u6539\u786C\u4F24\uFF08\u722C\u866B\u62E6\u622A\u3001CSR \u7A7A\u58F3\u3001\u6B63\u6587\u5927 iframe\u3001noindex\uFF09\u5219\u8FD4\u56DE\u9000\u51FA\u7801 2
    --json                           \u8F93\u51FA\u7ED3\u6784\u5316 JSON\uFF08\u542B actionableIssues \u4E0E err_class \u62A5\u9519\u5206\u5C42\uFF09

  links:
    <file|url>                       \u672C\u5730 HTML \u6587\u4EF6\u8DEF\u5F84\u6216\u7EBF\u4E0A URL
    --base <url>                     \u53EF\u9009\uFF1A\u4E3A\u672C\u5730 HTML \u6307\u5B9A\u89C4\u8303\u57FA\u51C6 URL\uFF08\u7701\u7565\u65F6\u5C1D\u8BD5\u8BFB\u53D6 canonical\uFF09
    --out <file>                     \u53EF\u9009\uFF1A\u5C06\u53BB\u91CD\u540E\u7684\u540C\u7AD9\u94FE\u63A5\u6309\u884C\u5199\u5165\u6587\u4EF6
    --allow-localhost                \u4EC5\u7528\u4E8E\u672C\u5730\u6D4B\u8BD5\u653E\u884C\u56DE\u73AF\u5730\u5740
    --json                           \u8F93\u51FA\u7ED3\u6784\u5316 JSON

  push:
    <sitemap>                        \u8FDC\u7AEF sitemap.xml URL\uFF08https://...\uFF09\u6216\u672C\u5730 ./sitemap.xml \u6587\u4EF6\u8DEF\u5F84
    --urls <u1,u2>                   \u53EF\u9009\u76F4\u63A5\u6307\u5B9A\u5F85\u63A8\u9001 URL\uFF08\u9017\u53F7\u5206\u9694\uFF0C\u53EF\u66FF\u4EE3 sitemap\uFF09
    --indexnow                       \u542F\u7528 IndexNow \u63A8\u9001\uFF08\u8BFB\u53D6 --indexnow-key \u6216\u73AF\u5883\u53D8\u91CF INDEXNOW_KEY\uFF09
    --indexnow-key <key>             \u663E\u5F0F\u6307\u5B9A IndexNow \u5BC6\u94A5
    --indexnow-key-location <url>    \u53EF\u9009\u81EA\u5B9A\u4E49 IndexNow keyLocation\uFF08\u9ED8\u8BA4 https://<host>/<key>.txt\uFF09
    --baidu                          \u542F\u7528\u767E\u5EA6\u666E\u901A\u6536\u5F55 API \u63A8\u9001\uFF08\u8BFB\u53D6 --baidu-token \u6216\u73AF\u5883\u53D8\u91CF BAIDU_PUSH_TOKEN\uFF09
    --baidu-token <token>            \u663E\u5F0F\u6307\u5B9A\u767E\u5EA6\u63A8\u9001 token\uFF08\u8F93\u51FA\u4E0E\u65E5\u5FD7\u81EA\u52A8\u8131\u654F\u4E3A ***\uFF09
    --submit                         \u663E\u5F0F\u6267\u884C\u771F\u5B9E POST\uFF08\u9ED8\u8BA4 dry-run\uFF0C\u4E0D\u53D1\u5916\u90E8\u63A8\u9001\u8BF7\u6C42\uFF09
    --allow-localhost                \u4EC5\u7528\u4E8E\u672C\u5730\u6D4B\u8BD5\u653E\u884C\u56DE\u73AF sitemap
    --json                           \u8F93\u51FA\u7ED3\u6784\u5316 JSON

  review:
    --brand <\u54C1\u724C\u540D>                  \u89C4\u8303\u54C1\u724C\u540D\uFF08\u5FC5\u586B\uFF09
    --title <\u6807\u9898>                    \u53EF\u9009\u6807\u9898\uFF08\u7701\u7565\u65F6\u81EA\u52A8\u4ECE Markdown frontmatter \u6216\u9996\u884C H1 \u63D0\u53D6\uFF09
    --platform <\u5E73\u53F0>                 general | wechat | xiaohongshu | authority_media
    --identity <\u8D26\u53F7\u8EAB\u4EFD>             community_personal | official_verified | owned_site | partner_media
    --compare                        \u6807\u8BB0\u4E3A\u591A\u54C1\u724C\u5BA2\u89C2\u6A2A\u8BC4\u6587\u7AE0\uFF08\u542F\u7528\u591A\u65B9\u6848\u5BBD\u5EA6\u4E0E\u9002\u7528\u8FB9\u754C\u68C0\u67E5\uFF09
    --site <\u5B98\u7F51URL>                  \u53EF\u9009\u5B98\u7F51\u5730\u5740\uFF08\u7528\u4E8E\u6838\u5BF9 JSON-LD sameAs \u81EA\u6307\uFF09
    --queries <\u8BCD1,\u8BCD2>               \u53EF\u9009\u76EE\u6807\u68C0\u7D22\u8BCD\uFF08\u9017\u53F7\u5206\u9694\uFF09
    --evidence <\u4F9D\u636E1,\u4F9D\u636E2>          \u53EF\u9009\u5FC5\u5199\u786C\u6838\u4F9D\u636E\uFF08\u9017\u53F7\u5206\u9694\uFF09
    --json                           \u8F93\u51FA\u7ED3\u6784\u5316 JSON

  logs:
    --top <N>                        \u70ED\u95E8\u8DEF\u5F84\u4E0E\u843D\u5730\u9875\u5C55\u793A\u6570\u91CF\uFF08\u9ED8\u8BA4 10\uFF09
    --json                           \u8F93\u51FA\u7ED3\u6784\u5316 JSON`);
}
function splitCsv(raw) {
  if (!raw) return [];
  return raw.split(/[,，]/).map((s) => s.trim()).filter(Boolean);
}
function parseFlags(argv) {
  const positional = [];
  const flags = {};
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === "-h" || arg === "--help") {
      flags.help = true;
    } else if (arg === "-v" || arg === "--version") {
      flags.version = true;
    } else if (arg.startsWith("--")) {
      const eqIdx = arg.indexOf("=");
      if (eqIdx > 2) {
        flags[arg.slice(2, eqIdx)] = arg.slice(eqIdx + 1);
      } else {
        const key = arg.slice(2);
        const next = argv[i + 1];
        if (["json", "allow-localhost", "compare", "indexnow", "baidu", "submit"].includes(key) || !next || next.startsWith("-")) {
          flags[key] = true;
        } else {
          flags[key] = next;
          i += 1;
        }
      }
    } else {
      positional.push(arg);
    }
  }
  return { positional, flags };
}
var jsonOutputRequested = false;
async function main() {
  const { positional, flags } = parseFlags(process.argv.slice(2));
  jsonOutputRequested = flags.json === true;
  const cmd = positional[0];
  if (flags.version) {
    console.log(KEYGEO_CLI_VERSION);
    return;
  }
  if (!cmd || flags.help) {
    printHelp();
    return;
  }
  if (cmd === "check") {
    const fileFlag = typeof flags.file === "string" ? flags.file.trim() : "";
    const targetUrl = positional[1]?.trim() ?? "";
    const failOn = typeof flags["fail-on"] === "string" ? flags["fail-on"].toLowerCase() : "";
    if (fileFlag && targetUrl) {
      throw new KeygeoCliError({
        code: "INVALID_ARGS",
        errClass: "user",
        message: "\u4E0D\u80FD\u540C\u65F6\u4F20\u5165\u7EBF\u4E0A URL \u4E0E --file \u53C2\u6570",
        hint: "\u68C0\u67E5\u7EBF\u4E0A\u7AD9\u70B9\u8BF7\u7528 keygeo check https://example.com\uFF1B\u79BB\u7EBF\u68C0\u67E5\u672C\u5730\u6587\u4EF6\u8BF7\u7528 keygeo check --file ./dist/index.html --base https://example.com/"
      });
    }
    if (!fileFlag && !targetUrl) {
      throw new KeygeoCliError({
        code: "INVALID_ARGS",
        errClass: "user",
        message: "\u8BF7\u63D0\u4F9B\u9700\u8981\u4F53\u68C0\u7684 URL \u6216 --file \u672C\u5730 HTML \u8DEF\u5F84",
        hint: "\u793A\u4F8B\uFF1Akeygeo check https://example.com --pages 5 \u6216 keygeo check --file ./dist/index.html"
      });
    }
    const audit2 = fileFlag ? runKeygeoLocalHtmlAudit({
      filePath: fileFlag,
      baseUrl: typeof flags.base === "string" ? flags.base : void 0
    }) : await runKeygeoWebsiteAudit({
      url: targetUrl,
      pages: typeof flags.pages === "string" && Number.isFinite(Number(flags.pages)) ? Number(flags.pages) : 1,
      allowLocalhost: flags["allow-localhost"] === true
    });
    if (flags.json === true) {
      console.log(JSON.stringify(audit2, null, 2));
    } else {
      console.log(formatWebsiteAuditText(audit2));
    }
    if (failOn === "p0" && audit2.hasP0) {
      process.exitCode = 2;
    }
    return;
  }
  if (cmd === "links") {
    const target = (typeof flags.file === "string" ? flags.file : positional[1])?.trim() ?? "";
    if (!target) {
      throw new KeygeoCliError({
        code: "INVALID_ARGS",
        errClass: "user",
        message: "\u8BF7\u63D0\u4F9B\u5F85\u56DE\u626B\u5B50\u94FE\u7684\u672C\u5730 HTML \u6587\u4EF6\u8DEF\u5F84\u6216\u7EBF\u4E0A URL",
        hint: "\u793A\u4F8B\uFF1Akeygeo links ./dist/index.html --base https://example.com/ --out ./urls.txt"
      });
    }
    const result2 = await runKeygeoLinksScan({
      target,
      baseUrl: typeof flags.base === "string" ? flags.base : void 0,
      outFile: typeof flags.out === "string" ? flags.out : void 0,
      allowLocalhost: flags["allow-localhost"] === true
    });
    if (flags.json === true) {
      console.log(JSON.stringify(result2, null, 2));
    } else {
      console.log(formatLinksScanText(result2));
    }
    return;
  }
  if (cmd === "skill-prompt") {
    const payload = buildKeygeoSkillInstallPrompt();
    if (flags.json === true) {
      console.log(JSON.stringify(payload, null, 2));
    } else {
      console.log(payload.prompt);
    }
    return;
  }
  if (cmd === "push") {
    const sitemapTarget = positional[1];
    const inlineUrls = splitCsv(typeof flags.urls === "string" ? flags.urls : void 0);
    if (!sitemapTarget && inlineUrls.length === 0) {
      throw new KeygeoCliError({
        code: "INVALID_ARGS",
        errClass: "user",
        message: "\u8BF7\u63D0\u4F9B sitemap.xml \u8DEF\u5F84/URL \u6216 --urls \u53C2\u6570",
        hint: "\u793A\u4F8B\uFF1Akeygeo push https://example.com/sitemap.xml --indexnow --baidu"
      });
    }
    const report = await runSearchEnginePush({
      sitemap: sitemapTarget,
      urls: inlineUrls,
      indexnow: flags.indexnow === true,
      indexnowKey: typeof flags["indexnow-key"] === "string" ? flags["indexnow-key"] : void 0,
      indexnowKeyLocation: typeof flags["indexnow-key-location"] === "string" ? flags["indexnow-key-location"] : void 0,
      baidu: flags.baidu === true,
      baiduToken: typeof flags["baidu-token"] === "string" ? flags["baidu-token"] : void 0,
      submit: flags.submit === true,
      allowLocalhost: flags["allow-localhost"] === true,
      indexnowEndpoint: typeof flags["indexnow-endpoint"] === "string" ? flags["indexnow-endpoint"] : void 0,
      baiduEndpoint: typeof flags["baidu-endpoint"] === "string" ? flags["baidu-endpoint"] : void 0
    });
    if (flags.json === true) {
      console.log(JSON.stringify(report, null, 2));
    } else {
      console.log(formatSearchPushText(report));
    }
    return;
  }
  if (cmd === "review") {
    const filePath = positional[1];
    const brandName = typeof flags.brand === "string" ? flags.brand.trim() : "";
    if (!filePath || !brandName) {
      throw new KeygeoCliError({
        code: "INVALID_ARGS",
        errClass: "user",
        message: "\u8BF7\u63D0\u4F9B Markdown \u6587\u4EF6\u8DEF\u5F84\u4E0E --brand \u53C2\u6570",
        hint: '\u793A\u4F8B\uFF1Akeygeo review ./post.md --brand "\u9752\u79BE\u667A\u4F01"'
      });
    }
    const result2 = reviewMarkdownFile({
      filePath,
      brandName,
      title: typeof flags.title === "string" ? flags.title : void 0,
      platform: typeof flags.platform === "string" ? flags.platform : void 0,
      accountIdentity: typeof flags.identity === "string" ? flags.identity : void 0,
      requireMultiBrandCompare: flags.compare === true ? true : void 0,
      siteUrl: typeof flags.site === "string" ? flags.site : void 0,
      searchQueries: splitCsv(typeof flags.queries === "string" ? flags.queries : void 0),
      mustIncludeEvidence: splitCsv(typeof flags.evidence === "string" ? flags.evidence : void 0)
    });
    if (flags.json === true) {
      console.log(JSON.stringify(result2, null, 2));
    } else {
      console.log(formatDraftReviewText({
        label: result2.resolvedTitle || result2.filePath,
        brandName,
        review: result2.review
      }));
    }
    return;
  }
  if (cmd === "logs") {
    const logPath = positional[1];
    if (!logPath) {
      throw new KeygeoCliError({
        code: "INVALID_ARGS",
        errClass: "user",
        message: "\u8BF7\u63D0\u4F9B Nginx \u6216 Cloudflare \u65E5\u5FD7\u6587\u4EF6\u8DEF\u5F84",
        hint: "\u793A\u4F8B\uFF1Akeygeo logs ./access.log"
      });
    }
    const topN = typeof flags.top === "string" ? Number(flags.top) : 10;
    const report = await analyzeLogFile(logPath, {
      topN: Number.isFinite(topN) ? topN : 10
    });
    if (flags.json === true) {
      console.log(JSON.stringify(report, null, 2));
    } else {
      console.log(formatLogAnalysisText(report));
    }
    return;
  }
  if (cmd === "mcp") {
    await runLocalMcpStdioServer();
    return;
  }
  throw new KeygeoCliError({
    code: "UNKNOWN_COMMAND",
    errClass: "user",
    message: `\u672A\u77E5\u5B50\u547D\u4EE4\uFF1A${cmd}`,
    hint: "\u8BF7\u8FD0\u884C keygeo --help \u67E5\u770B\u53EF\u7528\u547D\u4EE4\uFF08check / links / push / review / logs / skill-prompt / mcp\uFF09\u3002"
  });
}
main().catch((error) => {
  const structured = classifyCliError(error);
  if (jsonOutputRequested) {
    console.error(formatCliErrorJson(structured));
  } else {
    console.error(formatCliErrorText(structured));
  }
  process.exitCode = 1;
});
