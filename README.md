# QFMulLanguage

学习应用与语音工具的分类源码仓库。

## 学习应用

| 应用 | 平台 / 内容 | 目录 |
| --- | --- | --- |
| 语文每日一练 | Android；教材自测、背诵清单 | [android-app](apps/learning/android-app) |
| 语文每日一练电脑版 | 浏览器本地离线入口 | [pc-app](apps/learning/pc-app) |
| 青峰英语背诵检查 | Android；英语词卡、发音与检查 | [english-app](apps/learning/english-app) |
| 吉吉国王学粤语 | Android / 桌面网页；粤语课程与发音 | [cantonese-app](apps/learning/cantonese-app) |
| 高中语文背诵检查 | Android；离线背诵识别与核对 | [recitation-app](apps/learning/recitation-app) |
| 语文学习网页入口 | 独立网页前端 | [chinese-web](apps/learning/chinese-web/dist) |

## 语音工具

| 应用 | 平台 / 内容 | 目录 |
| --- | --- | --- |
| 粤语配音工作台 | Windows / Android；语音合成与音色库 | [musicLib](apps/speech/musicLib) |

同类应用保留原目录名和内部相对结构；跨分类的配音工作台与粤语 App 路径已适配。本地原项目没有移动。

## 安装与构建

各项目 README 包含原使用及构建步骤。仓库包含可直接打开的语文电脑版 HTML，以及当前小型安装包；大体积完整版、模型和媒体的状态见 [资源与构建边界](docs/asset-boundaries.md) 和 [安装包清单](docs/release-artifacts.json)。

第三方许可与来源说明随各项目保留；不上传私钥、密码、个人录音或运行数据。本次归档不代表已在所有设备上复测。
