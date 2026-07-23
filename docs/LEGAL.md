# 法律和安全说明 / Legal and Safety Notice

## 中文

本文档不是法律意见。Dadai 是一个实验性质的软件项目，使用者和部署者应根据所在地法律法规、学校规则、家庭监护要求和所接入模型服务的条款自行判断是否适合使用。

### 儿童使用说明

- Dadai 不能替代家长、监护人、教师或专业人士的判断。
- Dadai 的策略引擎和输出检查只能降低风险，不能保证模型输出永远正确、安全、适龄或合规。
- 儿童使用时建议由家长或监护人配置规则、定期查看使用效果，并根据孩子年龄和成熟度调整限制。
- 不建议让儿童在系统中输入真实姓名、住址、学校、电话、证件、账号、照片等敏感个人信息。
- 如果接入第三方模型 API，输入内容可能会发送给第三方服务。请先阅读并接受对应服务的隐私政策和服务条款。

### 教育和医疗等场景

- Dadai 不是正式教育评价工具，不能替代教师批改、学校课程或专业教育评估。
- Dadai 不提供医疗、心理、法律、财务或其他专业建议。
- 如果孩子表达自伤、伤害他人、被伤害、严重焦虑或其他紧急风险，应立即寻求家长、学校、当地紧急服务或专业机构帮助。

### 部署者责任

部署者应负责：

- 选择合适的模型服务和部署位置。
- 配置访问范围，例如默认只监听 `127.0.0.1`。
- 管理本地数据库和日志中的对话内容。
- 定期检查 `config/child.yaml`、`config/modes.yaml`、`config/policies.yaml` 是否符合家庭规则。
- 在公开或多人环境部署前增加身份认证、HTTPS、日志脱敏、备份和数据删除机制。

### License

Dadai 使用 MIT License。许可证只说明软件使用、复制、修改和分发权限，不构成适龄、安全、合规或特定用途适用性的保证。

## English

This document is not legal advice. Dadai is experimental software. Users and deployers should decide whether it is appropriate based on local laws, school rules, family supervision requirements, and the terms of the model service they connect.

### Child Use Notice

- Dadai does not replace the judgment of parents, guardians, teachers, or professionals.
- Dadai's policy engine and output guard can reduce risk, but they cannot guarantee that model outputs are always correct, safe, age-appropriate, or compliant.
- Children should use Dadai under rules configured by parents or guardians, with regular review and adjustment based on age and maturity.
- Children should not enter sensitive personal information such as real names, addresses, schools, phone numbers, ID numbers, account credentials, or photos.
- If Dadai connects to a third-party model API, user input may be sent to that service. Read and accept that provider's privacy policy and terms first.

### Education, Medical, and Other Sensitive Contexts

- Dadai is not a formal educational assessment tool and does not replace teacher grading, school curriculum, or professional educational evaluation.
- Dadai does not provide medical, psychological, legal, financial, or other professional advice.
- If a child expresses self-harm, intent to harm others, abuse, severe anxiety, or other urgent risk, seek help from a parent, school, local emergency service, or qualified professional immediately.

### Deployer Responsibilities

Deployers are responsible for:

- Choosing an appropriate model service and deployment location.
- Configuring the access scope, such as listening only on `127.0.0.1` by default.
- Managing local database and log contents.
- Regularly reviewing `config/child.yaml`, `config/modes.yaml`, and `config/policies.yaml` against family rules.
- Adding authentication, HTTPS, log redaction, backups, and data deletion mechanisms before public or multi-user deployment.

### License

Dadai uses the MIT License. The license grants rights to use, copy, modify, and distribute the software, but it does not guarantee age-appropriateness, safety, compliance, or fitness for a particular purpose.
