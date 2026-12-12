# API reference generated from repository OpenAPI

OpenAPI SHA-256: 39209ac2fc45b11a82dfcda63632a4c5535071b89a41c7857b8cb0b518b2b947

```json
{
  "components": {
    "schemas": {
      "AnalysisClientPolicy": {
        "properties": {
          "automaticRefund": {
            "const": true,
            "title": "Automaticrefund",
            "type": "boolean"
          },
          "balanceReserved": {
            "const": false,
            "title": "Balancereserved",
            "type": "boolean"
          },
          "chargeStage": {
            "const": "beforeAnalysis",
            "title": "Chargestage",
            "type": "string"
          },
          "creditsPerStartedMinute": {
            "title": "Creditsperstartedminute",
            "type": "integer"
          },
          "maxDurationMs": {
            "title": "Maxdurationms",
            "type": "integer"
          }
        },
        "required": [
          "maxDurationMs",
          "creditsPerStartedMinute",
          "balanceReserved",
          "chargeStage",
          "automaticRefund"
        ],
        "title": "AnalysisClientPolicy",
        "type": "object"
      },
      "ClientCapabilitiesResponse": {
        "properties": {
          "creditsBalance": {
            "title": "Creditsbalance",
            "type": "integer"
          },
          "limits": {
            "additionalProperties": true,
            "title": "Limits",
            "type": "object"
          },
          "policy": {
            "$ref": "#/components/schemas/AnalysisClientPolicy"
          },
          "preprocessingCreditsPerStartedMinute": {
            "anyOf": [
              {
                "type": "integer"
              },
              {
                "type": "null"
              }
            ],
            "title": "Preprocessingcreditsperstartedminute"
          }
        },
        "required": [
          "creditsBalance",
          "limits",
          "policy"
        ],
        "title": "ClientCapabilitiesResponse",
        "type": "object"
      },
      "DraftAsset": {
        "properties": {
          "downloadUrl": {
            "title": "Downloadurl",
            "type": "string"
          },
          "name": {
            "title": "Name",
            "type": "string"
          },
          "sizeBytes": {
            "exclusiveMinimum": 0.0,
            "title": "Sizebytes",
            "type": "integer"
          }
        },
        "required": [
          "name",
          "sizeBytes",
          "downloadUrl"
        ],
        "title": "DraftAsset",
        "type": "object"
      },
      "DraftSegment": {
        "properties": {
          "endMs": {
            "title": "Endms",
            "type": "integer"
          },
          "startMs": {
            "title": "Startms",
            "type": "integer"
          },
          "text": {
            "title": "Text",
            "type": "string"
          }
        },
        "required": [
          "startMs",
          "endMs",
          "text"
        ],
        "title": "DraftSegment",
        "type": "object"
      },
      "DraftVideoFacts": {
        "properties": {
          "fps": {
            "anyOf": [
              {
                "type": "number"
              },
              {
                "type": "null"
              }
            ],
            "title": "Fps"
          },
          "height": {
            "anyOf": [
              {
                "type": "integer"
              },
              {
                "type": "null"
              }
            ],
            "title": "Height"
          },
          "platform": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Platform"
          },
          "width": {
            "anyOf": [
              {
                "type": "integer"
              },
              {
                "type": "null"
              }
            ],
            "title": "Width"
          }
        },
        "required": [
          "platform",
          "width",
          "height",
          "fps"
        ],
        "title": "DraftVideoFacts",
        "type": "object"
      },
      "HTTPValidationError": {
        "properties": {
          "detail": {
            "items": {
              "$ref": "#/components/schemas/ValidationError"
            },
            "title": "Detail",
            "type": "array"
          }
        },
        "title": "HTTPValidationError",
        "type": "object"
      },
      "JobStatus": {
        "enum": [
          "CREATED",
          "QUEUED",
          "INGESTING",
          "PREPROCESSING",
          "TRANSCRIBING",
          "ANALYZING",
          "SYNTHESIZING",
          "VALIDATING",
          "MATERIALS_READY",
          "COMPLETED",
          "PARTIAL",
          "FAILED",
          "CANCEL_REQUESTED",
          "CANCELLED",
          "EXPIRED",
          "BLOCKED"
        ],
        "title": "JobStatus",
        "type": "string"
      },
      "LinkAnalysisSubmissionRequest": {
        "additionalProperties": false,
        "properties": {
          "mode": {
            "default": "skill",
            "enum": [
              "full",
              "script",
              "marketing",
              "remake",
              "skill"
            ],
            "title": "Mode",
            "type": "string"
          },
          "options": {
            "anyOf": [
              {
                "$ref": "#/components/schemas/SubmissionOptions"
              },
              {
                "type": "null"
              }
            ]
          },
          "sourceUrl": {
            "maxLength": 4096,
            "minLength": 1,
            "title": "Sourceurl",
            "type": "string"
          }
        },
        "required": [
          "sourceUrl"
        ],
        "title": "LinkAnalysisSubmissionRequest",
        "type": "object"
      },
      "LocalDraftInstruction": {
        "properties": {
          "instruction": {
            "title": "Instruction",
            "type": "string"
          },
          "jobId": {
            "format": "uuid",
            "title": "Jobid",
            "type": "string"
          },
          "revision": {
            "title": "Revision",
            "type": "string"
          },
          "stage": {
            "enum": [
              "analysis",
              "creative"
            ],
            "title": "Stage",
            "type": "string"
          }
        },
        "required": [
          "jobId",
          "revision",
          "stage",
          "instruction"
        ],
        "title": "LocalDraftInstruction",
        "type": "object"
      },
      "LocalDraftMaterials": {
        "properties": {
          "assets": {
            "items": {
              "$ref": "#/components/schemas/DraftAsset"
            },
            "title": "Assets",
            "type": "array"
          },
          "durationMs": {
            "anyOf": [
              {
                "type": "integer"
              },
              {
                "type": "null"
              }
            ],
            "title": "Durationms"
          },
          "jobId": {
            "format": "uuid",
            "title": "Jobid",
            "type": "string"
          },
          "outputLanguage": {
            "title": "Outputlanguage",
            "type": "string"
          },
          "revision": {
            "title": "Revision",
            "type": "string"
          },
          "title": {
            "title": "Title",
            "type": "string"
          },
          "transcript": {
            "items": {
              "$ref": "#/components/schemas/DraftSegment"
            },
            "title": "Transcript",
            "type": "array"
          },
          "video": {
            "$ref": "#/components/schemas/DraftVideoFacts"
          }
        },
        "required": [
          "jobId",
          "revision",
          "title",
          "outputLanguage",
          "durationMs",
          "video",
          "transcript",
          "assets"
        ],
        "title": "LocalDraftMaterials",
        "type": "object"
      },
      "ReportContentResponse": {
        "properties": {
          "availableViews": {
            "items": {
              "type": "string"
            },
            "title": "Availableviews",
            "type": "array"
          },
          "complete": {
            "title": "Complete",
            "type": "boolean"
          },
          "content": {
            "title": "Content",
            "type": "string"
          },
          "contentVersion": {
            "title": "Contentversion",
            "type": "string"
          },
          "jobId": {
            "title": "Jobid",
            "type": "string"
          },
          "missingViews": {
            "items": {
              "type": "string"
            },
            "title": "Missingviews",
            "type": "array"
          },
          "nextCursor": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Nextcursor"
          },
          "reportId": {
            "title": "Reportid",
            "type": "string"
          },
          "reportStatus": {
            "title": "Reportstatus",
            "type": "string"
          },
          "view": {
            "enum": [
              "summary",
              "analysis",
              "creative"
            ],
            "title": "View",
            "type": "string"
          }
        },
        "required": [
          "jobId",
          "reportId",
          "view",
          "contentVersion",
          "content",
          "complete",
          "nextCursor",
          "reportStatus",
          "availableViews",
          "missingViews"
        ],
        "title": "ReportContentResponse",
        "type": "object"
      },
      "SubmissionOptions": {
        "additionalProperties": false,
        "properties": {
          "detectSubtitles": {
            "default": true,
            "title": "Detectsubtitles",
            "type": "boolean"
          },
          "generateRemakePrompts": {
            "default": false,
            "title": "Generateremakeprompts",
            "type": "boolean"
          },
          "localPreprocessingRate": {
            "anyOf": [
              {
                "maximum": 429496729.0,
                "minimum": 1.0,
                "type": "integer"
              },
              {
                "type": "null"
              }
            ],
            "title": "Localpreprocessingrate"
          },
          "outputLanguage": {
            "default": "zh-CN",
            "enum": [
              "zh-CN",
              "en-US"
            ],
            "title": "Outputlanguage",
            "type": "string"
          },
          "retainOriginal": {
            "default": true,
            "title": "Retainoriginal",
            "type": "boolean"
          },
          "retentionDays": {
            "anyOf": [
              {
                "enum": [
                  7,
                  30,
                  90
                ],
                "type": "integer"
              },
              {
                "type": "null"
              }
            ],
            "title": "Retentiondays"
          },
          "speakerDiarization": {
            "default": true,
            "title": "Speakerdiarization",
            "type": "boolean"
          }
        },
        "title": "SubmissionOptions",
        "type": "object"
      },
      "SubmissionReceipt": {
        "additionalProperties": false,
        "properties": {
          "acceptedAt": {
            "format": "date-time",
            "title": "Acceptedat",
            "type": "string"
          },
          "jobId": {
            "format": "uuid",
            "title": "Jobid",
            "type": "string"
          },
          "mediaId": {
            "format": "uuid",
            "title": "Mediaid",
            "type": "string"
          }
        },
        "required": [
          "jobId",
          "mediaId",
          "acceptedAt"
        ],
        "title": "SubmissionReceipt",
        "type": "object"
      },
      "ValidationError": {
        "properties": {
          "ctx": {
            "title": "Context",
            "type": "object"
          },
          "input": {
            "title": "Input"
          },
          "loc": {
            "items": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "integer"
                }
              ]
            },
            "title": "Location",
            "type": "array"
          },
          "msg": {
            "title": "Message",
            "type": "string"
          },
          "type": {
            "title": "Error Type",
            "type": "string"
          }
        },
        "required": [
          "loc",
          "msg",
          "type"
        ],
        "title": "ValidationError",
        "type": "object"
      }
    }
  },
  "openapi": "3.1.0",
  "paths": {
    "/api/v1/analysis-jobs": {
      "get": {
        "operationId": "list_analysis_jobs_api_v1_analysis_jobs_get",
        "parameters": [
          {
            "in": "query",
            "name": "cursor",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "format": "uuid",
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Cursor"
            }
          },
          {
            "in": "query",
            "name": "limit",
            "required": false,
            "schema": {
              "default": 25,
              "maximum": 100,
              "minimum": 1,
              "title": "Limit",
              "type": "integer"
            }
          },
          {
            "in": "query",
            "name": "status",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "$ref": "#/components/schemas/JobStatus"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Status"
            }
          },
          {
            "in": "query",
            "name": "platform",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "maxLength": 64,
                  "minLength": 1,
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Platform"
            }
          },
          {
            "in": "query",
            "name": "mode",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "enum": [
                    "full",
                    "script",
                    "marketing",
                    "remake",
                    "skill"
                  ],
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Mode"
            }
          },
          {
            "in": "query",
            "name": "q",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "maxLength": 256,
                  "minLength": 1,
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Q"
            }
          },
          {
            "in": "query",
            "name": "createdFrom",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "format": "date-time",
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Createdfrom"
            }
          },
          {
            "in": "query",
            "name": "createdTo",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "format": "date-time",
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Createdto"
            }
          },
          {
            "in": "query",
            "name": "sort",
            "required": false,
            "schema": {
              "default": "createdAt",
              "enum": [
                "createdAt",
                "updatedAt"
              ],
              "title": "Sort",
              "type": "string"
            }
          },
          {
            "in": "query",
            "name": "direction",
            "required": false,
            "schema": {
              "default": "desc",
              "enum": [
                "asc",
                "desc"
              ],
              "title": "Direction",
              "type": "string"
            }
          },
          {
            "in": "header",
            "name": "authorization",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Authorization"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "additionalProperties": true,
                  "title": "Response List Analysis Jobs Api V1 Analysis Jobs Get",
                  "type": "object"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "summary": "List Analysis Jobs",
        "tags": [
          "analysis"
        ]
      }
    },
    "/api/v1/analysis-jobs/{job_id}": {
      "get": {
        "operationId": "get_analysis_job_api_v1_analysis_jobs__job_id__get",
        "parameters": [
          {
            "in": "path",
            "name": "job_id",
            "required": true,
            "schema": {
              "format": "uuid",
              "title": "Job Id",
              "type": "string"
            }
          },
          {
            "in": "header",
            "name": "authorization",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Authorization"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "additionalProperties": true,
                  "title": "Response Get Analysis Job Api V1 Analysis Jobs  Job Id  Get",
                  "type": "object"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "summary": "Get Analysis Job",
        "tags": [
          "analysis"
        ]
      }
    },
    "/api/v1/analysis-jobs/{job_id}/local-draft/instructions/{stage}": {
      "get": {
        "operationId": "draft_instruction_api_v1_analysis_jobs__job_id__local_draft_instructions__stage__get",
        "parameters": [
          {
            "in": "path",
            "name": "stage",
            "required": true,
            "schema": {
              "enum": [
                "analysis",
                "creative"
              ],
              "title": "Stage",
              "type": "string"
            }
          },
          {
            "in": "path",
            "name": "job_id",
            "required": true,
            "schema": {
              "format": "uuid",
              "title": "Job Id",
              "type": "string"
            }
          },
          {
            "in": "query",
            "name": "revision",
            "required": true,
            "schema": {
              "pattern": "^[a-f0-9]{64}$",
              "title": "Revision",
              "type": "string"
            }
          },
          {
            "in": "header",
            "name": "authorization",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Authorization"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/LocalDraftInstruction"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "summary": "Draft Instruction",
        "tags": [
          "analysis"
        ]
      }
    },
    "/api/v1/analysis-jobs/{job_id}/local-draft/materials": {
      "get": {
        "operationId": "draft_materials_api_v1_analysis_jobs__job_id__local_draft_materials_get",
        "parameters": [
          {
            "in": "path",
            "name": "job_id",
            "required": true,
            "schema": {
              "format": "uuid",
              "title": "Job Id",
              "type": "string"
            }
          },
          {
            "in": "header",
            "name": "authorization",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Authorization"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/LocalDraftMaterials"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "summary": "Draft Materials",
        "tags": [
          "analysis"
        ]
      }
    },
    "/api/v1/analysis-submissions": {
      "post": {
        "operationId": "submit_link_analysis_api_v1_analysis_submissions_post",
        "parameters": [
          {
            "in": "header",
            "name": "Idempotency-Key",
            "required": true,
            "schema": {
              "maxLength": 128,
              "minLength": 1,
              "title": "Idempotency-Key",
              "type": "string"
            }
          },
          {
            "in": "header",
            "name": "authorization",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Authorization"
            }
          },
          {
            "description": "Optional non-negative decimal balance precondition (0..2147483647). An accepted receipt replays first. New acceptance compares under the credits lock; a mismatch returns 412 CREDITS_BALANCE_CHANGED. Equal duplicate values are allowed.",
            "in": "header",
            "name": "If-Credits-Balance",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "maximum": 2147483647,
                  "minimum": 0,
                  "type": "integer"
                },
                {
                  "type": "null"
                }
              ],
              "description": "Optional non-negative decimal balance precondition (0..2147483647). An accepted receipt replays first. New acceptance compares under the credits lock; a mismatch returns 412 CREDITS_BALANCE_CHANGED. Equal duplicate values are allowed.",
              "title": "If-Credits-Balance"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/LinkAnalysisSubmissionRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "202": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/SubmissionReceipt"
                }
              }
            },
            "description": "Successful Response"
          },
          "409": {
            "description": "Submission conflict, insufficient credits, or preprocessing disabled."
          },
          "412": {
            "description": "CREDITS_BALANCE_CHANGED or PREPROCESSING_RATE_CHANGED. No new job accepted."
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "summary": "Submit Link Analysis",
        "tags": [
          "analysis"
        ]
      }
    },
    "/api/v1/reports/{job_id}/content": {
      "get": {
        "operationId": "get_report_content_api_v1_reports__job_id__content_get",
        "parameters": [
          {
            "in": "path",
            "name": "job_id",
            "required": true,
            "schema": {
              "format": "uuid",
              "title": "Job Id",
              "type": "string"
            }
          },
          {
            "in": "query",
            "name": "view",
            "required": false,
            "schema": {
              "default": "summary",
              "enum": [
                "summary",
                "analysis",
                "creative"
              ],
              "title": "View",
              "type": "string"
            }
          },
          {
            "in": "query",
            "name": "cursor",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "maxLength": 2048,
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Cursor"
            }
          },
          {
            "in": "header",
            "name": "authorization",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Authorization"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/ReportContentResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "summary": "Get Report Content",
        "tags": [
          "reports"
        ]
      }
    },
    "/api/v1/usage/client-capabilities": {
      "get": {
        "operationId": "get_client_capabilities_api_v1_usage_client_capabilities_get",
        "parameters": [
          {
            "in": "header",
            "name": "authorization",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Authorization"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/ClientCapabilitiesResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "summary": "Get Client Capabilities",
        "tags": [
          "usage"
        ]
      }
    }
  }
}
```
