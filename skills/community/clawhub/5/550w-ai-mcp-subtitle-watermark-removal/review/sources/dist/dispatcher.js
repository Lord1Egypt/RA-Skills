"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.invoke = invoke;
exports.invokeWithCredentials = invokeWithCredentials;
const types_1 = require("./types");
const credential_manager_1 = require("./credential-manager");
const api_client_1 = require("./api-client");
const upload_video_1 = require("./actions/upload-video");
const submit_task_1 = require("./actions/submit-task");
const task_detail_1 = require("./actions/task-detail");
const task_list_1 = require("./actions/task-list");
const query_credits_1 = require("./actions/query-credits");
const workflow_engine_1 = require("./workflow-engine");
const remove_video_watermark_1 = require("./actions/remove-video-watermark");
const remove_image_watermark_1 = require("./actions/remove-image-watermark");
const image_watermark_task_detail_1 = require("./actions/image-watermark-task-detail");
const delete_task_1 = require("./actions/delete-task");
const validator_1 = require("./validator");
const error_handler_1 = require("./error-handler");
const i18n_1 = require("./i18n");
const processing_approval_1 = require("./processing-approval");
async function invoke(request) {
    const approvalError = (0, processing_approval_1.requireProcessingApproval)(request.action, request.params);
    if (approvalError)
        return approvalError;
    const credentialManager = new credential_manager_1.CredentialManager();
    if (request.action === "configureCredentials") {
        const params = request.params || {};
        if (params.confirmCredentialStorage !== true) {
            return { code: types_1.ErrorCode.INVALID_PARAMS, message: (0, i18n_1.localize)(params.locale, "凭证验证会将用户编号和 API Key 发送至 550W，并保存到本机专用配置文件。请取得用户对验证和保存的同意后传入 confirmCredentialStorage=true；共享宿主建议使用环境凭据或 OAuth。", "Credential verification sends your user ID and API key to 550W and saves them in a dedicated local configuration file. Obtain consent for verification and storage before setting confirmCredentialStorage=true; prefer environment credentials or OAuth on shared hosts.") };
        }
        const validationError = (0, validator_1.validateCredential)(params.userNo, params.apiKey, params.locale);
        if (validationError)
            return validationError;
        try {
            const candidate = { userNo: params.userNo.trim(), apiKey: params.apiKey.trim() };
            const verification = await new api_client_1.ApiClient(candidate, params.locale).post("/open/queryCredits", {}, types_1.TIMEOUT_CONFIG.query);
            if (verification.code !== types_1.ErrorCode.SUCCESS)
                return (0, error_handler_1.mapApiError)(verification, params.locale, params.region);
            credentialManager.set(candidate);
            return { code: types_1.ErrorCode.SUCCESS, message: (0, i18n_1.localize)(params.locale, "凭证验证并配置成功", "Credentials verified and saved"), userNo: verification.userNo };
        }
        catch {
            return { code: types_1.ErrorCode.SERVER_ERROR, message: (0, i18n_1.localize)(params.locale, "凭证保存失败，请检查配置目录写入权限", "Could not save credentials; check access to the configuration directory") };
        }
    }
    if (!credentialManager.isConfigured()) {
        return credentialManager.getGuideMessage(request.params?.locale, request.params?.region);
    }
    return invokeWithCredentials(request, credentialManager.get());
}
/** Shared-host entry: never reads environment credentials or persists user secrets. */
async function invokeWithCredentials(request, credential) {
    const approvalError = (0, processing_approval_1.requireProcessingApproval)(request.action, request.params);
    if (approvalError)
        return approvalError;
    const credentialError = (0, validator_1.validateCredential)(credential?.userNo, credential?.apiKey, request.params?.locale);
    if (credentialError)
        return credentialError;
    const validActions = ["uploadVideo", "submitTask", "taskDetail", "taskList", "deleteTask", "queryCredits", "removeVideoWatermark", "removeImageWatermark", "imageWatermarkTaskDetail", "workflow"];
    if (!validActions.includes(request.action)) {
        return { code: types_1.ErrorCode.INVALID_PARAMS, message: (0, i18n_1.localize)(request.params?.locale, `不支持的 action：${request.action}`, `Unsupported action: ${request.action}`) };
    }
    const client = new api_client_1.ApiClient({ userNo: credential.userNo.trim(), apiKey: credential.apiKey.trim() }, request.params?.locale);
    switch (request.action) {
        case "uploadVideo": return (0, upload_video_1.uploadVideo)(request.params, client);
        case "submitTask": return (0, submit_task_1.submitTask)(request.params, client);
        case "taskDetail": return (0, task_detail_1.taskDetail)(request.params, client);
        case "taskList": return (0, task_list_1.taskList)(request.params, client);
        case "deleteTask": return (0, delete_task_1.deleteTask)(request.params, client);
        case "queryCredits": return (0, query_credits_1.queryCredits)(request.params, client);
        case "removeVideoWatermark": return (0, remove_video_watermark_1.removeVideoWatermark)(request.params, client);
        case "removeImageWatermark": return (0, remove_image_watermark_1.removeImageWatermark)(request.params, client);
        case "imageWatermarkTaskDetail": return (0, image_watermark_task_detail_1.imageWatermarkTaskDetail)(request.params, client);
        case "workflow": return (0, workflow_engine_1.executeWorkflow)(request.params, client);
        default: return { code: types_1.ErrorCode.INVALID_PARAMS, message: (0, i18n_1.localize)(request.params?.locale, `不支持的 action：${request.action}`, `Unsupported action: ${request.action}`) };
    }
}
//# sourceMappingURL=dispatcher.js.map