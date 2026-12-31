SUCCESS = 0
ERR_FORMAT_UNSUPPORTED = 40001
ERR_SIZE_EXCEEDED = 40002
ERR_IMAGE_CORRUPTED = 40003
ERR_THRESHOLD_INVALID = 40004
ERR_PARAMS_INVALID = 40005
ERR_RECORD_NOT_FOUND = 40401
ERR_MODEL_UNAVAILABLE = 50001
ERR_INFERENCE_FAILED = 50002
ERR_METRICS_PARSE_FAILED = 50003
ERR_STORAGE_FAILED = 50004
ERR_DATABASE = 50005
ERR_INTERNAL = 50000
ERR_CATEGORY_INVALID = 40006
ERR_CATEGORY_UNAVAILABLE = 40007
ERR_EXPERIMENTAL_REQUIRED = 40008
ERR_EXPERIMENTAL_CATEGORY_INVALID = 40009
ERR_DETECTION_MODE_INVALID = 40010
ERR_EXPERIMENTAL_CLOSED = 40011
ERR_REGISTRY_UNAVAILABLE = 50006

ERROR_DEFINITIONS = {
    SUCCESS: (200, "成功"),
    ERR_FORMAT_UNSUPPORTED: (400, "不支持的文件格式，仅支持 png / jpg / jpeg / bmp"),
    ERR_SIZE_EXCEEDED: (400, "图片大小超过上限 {maxUploadSizeMb} MB"),
    ERR_IMAGE_CORRUPTED: (400, "图片文件损坏或无法读取，请更换图片"),
    ERR_THRESHOLD_INVALID: (400, "阈值必须为 0～1 之间的数值"),
    ERR_PARAMS_INVALID: (400, "请求参数不合法"),
    ERR_RECORD_NOT_FOUND: (404, "检测记录不存在"),
    ERR_MODEL_UNAVAILABLE: (503, "模型文件加载失败，请检查模型检查点路径"),
    ERR_INFERENCE_FAILED: (500, "检测失败：{reason}"),
    ERR_METRICS_PARSE_FAILED: (500, "性能指标数据解析失败，请检查评估结果文件"),
    ERR_STORAGE_FAILED: (500, "检测结果保存失败，请重试"),
    ERR_DATABASE: (500, "数据服务暂不可用，请检查后端服务"),
    ERR_INTERNAL: (500, "服务内部错误，请查看后端日志"),
    ERR_CATEGORY_INVALID: (400, "产品类别仅支持 bottle / capsule / metal_nut"),
    ERR_CATEGORY_UNAVAILABLE: (400, "该类别暂无可用模型"),
    ERR_EXPERIMENTAL_REQUIRED: (
        400, "该类别为实验模型，请在实验检测模式下使用"
    ),
    ERR_EXPERIMENTAL_CATEGORY_INVALID: (
        400, "实验检测模式当前仅支持 capsule 类别"
    ),
    ERR_DETECTION_MODE_INVALID: (400, "检测模式参数不合法，仅支持 official / experimental"),
    ERR_EXPERIMENTAL_CLOSED: (
        400, "该类别已通过人工确认转为正式模型，请使用正式检测模式"
    ),
    ERR_REGISTRY_UNAVAILABLE: (500, "模型注册表不可用，请联系管理员检查 {path}"),
}


class BizException(Exception):
    def __init__(self, code, message, http_status):
        self.code = code
        self.message = message
        self.http_status = http_status
        super().__init__(message)


def raise_biz(code, **kwargs):
    http_status, template = ERROR_DEFINITIONS[code]
    message = template.format(**kwargs) if kwargs else template
    raise BizException(code, message, http_status)