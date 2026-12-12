# 吉吉国王学粤语

面向普通话使用者的粤语闯关应用。课程采用香港粤语常见口语，例句使用繁体字，附粤拼和简体普通话释义。

## 开始学习

- Android 8.0 及以上可安装 `release/吉吉国王学粤语-1.0.34.apk`。学习设置中的「声音测试」可播放提示音并显示当前媒体音量。「我的进度」底部显示 App 版本。
- 电脑上可用 Chrome 或 Edge 打开 `assets/index.html`。这是单文件离线版，界面、课程和音频都在网页内。更新时在原位置打开可继续使用该浏览器已有的学习记录。
- 课程点读和听力练习可离线使用。可在学习路线、课前或歌曲页选择男声、女声及 0.75×、1×、1.25×。设置会保存在本机。手机播放失败时会自动尝试本地备用播放，仍无法播放的听力题会显示文字提示。
- 课程例句、歌词朗读、六个单字声调和五组顺口溜提供预制的轻柔清晰女声，支持三档语速。六个声调按教学调型校准音高。安卓版顺口溜有单独的「女声示范」和「男声」按钮，内置练习音频额外提高音量并限制峰值。
- 从学习设置或「标注互译」打开「声音库」，可以离线对比「轻柔清晰女声」和「自然对话男声」。「发音对照」包含六个声调、三个入声韵尾、词组读音、语气词和口语变调。

## Microsoft 粤语离线音库（可选）

WanLung 男声和 HiuMaan 女声可用于课程点读、粤拼、声调、顺口溜和内置练习歌曲的歌词朗读，支持三档语速。在课程上方的「朗读音色」或「声音库」切换。当前版本的粤拼例音 `deu6`、`gep6`、`jen1`、`la3`、`lem2`、`o5`、`oet1`、`pet6`，以及音库之外的新文字，使用同类内置离线音色，播放时会提示。

「认识九声六调」原有的九声口诀单字和整句录音随包保留。可运行 `python import_tone_recordings.py "F:/sizhubazi/cantonese-tones/mp3"` 重新导入清单中的配对录音。运行 `python generate_microsoft_audio.py --edge` 可使用相同音色生成其余课程录音，缓存保存在 `build/microsoft-speech`，按原流程重新构建网页和 APK。这个批量制作步骤需要联网，学习阶段直接读本地音频。

制作有微软音频的安装包时，在电脑上为当前终端设置对应 Azure Speech 付费资源的 `AZURE_SPEECH_REGION` 和 `AZURE_SPEECH_KEY` 环境变量。运行 `python generate_microsoft_audio.py --dry-run` 可先检查素材范围。运行 `python generate_microsoft_audio.py` 将合成录音保存至 `assets/microsoft-audio`，随后按原流程构建网页和 APK。生成过程复用 `build/microsoft-speech` 中已保存的 WAV。学习和播放阶段无需联网或配置密钥。[Azure 合成接口](https://learn.microsoft.com/azure/ai-services/speech-service/rest-text-to-speech) [微软产品条款](https://www.microsoft.com/licensing/terms/en-US/productoffering/MicrosoftAzure/allprograms)

## 粤语歌曲

「粤语歌曲」页提供两首原创练习歌《早晨去飲茶》和《雨後一齊行》。可以离线听整首、逐句听唱或朗读。每句附歌词、粤拼和普通话释义。演唱使用轻柔女声音节，朗读可切换音色和语速。

《千千阕歌》黑胶版和《迷失的歌》可在应用内离线播放，并提供逐句粤拼、逐字对照、异读和点句跳转。跳转时间按视频字幕对齐。《迷失的歌》视频覆盖前 8 行，第 9–12 行可阅读和复制。安卓版按安装包中的文件路径读取视频，也可在歌曲页选择手机里同一版本的 MP4。点句跳转在 App 内使用。

## 电脑本机语音合成

双击 `启动本机粤语合成.cmd` 并等待模型就绪。启动器会打开可以使用本机语音的网页标签页。直接打开 `assets/index.html` 时，引擎菜单会显示「GPT-SoVITS 本机（需启动）」。服务已运行时，再次双击启动器可重新打开本机语音标签页。

在「标注互译」里选择「GPT-SoVITS 本机」、男声或女声和语速，处理文本后点击「朗读」。长文优先在句号、分号等位置切分，短句内的逗号保留给模型处理语气。每段以标准语速合成，再做温和均衡、保音高变速和短淡入淡出。生成的片段会依次播放，全部完成后可下载整段 WAV。

相同文字、参考录音、录音原文和语速会复用本机缓存。更换录音、原文或音频处理版本后会重新合成。缓存存放在 `build/sovits/speech-cache`，容量上限为 64 MiB。每次最多 300 字。更新音质处理后，在旧启动窗口按 Ctrl+C，再运行启动器。

课程、听力题和歌曲逐句朗读直接播放随应用打包的音频。自由文本合成使用已经安装的模型，通过本机回环地址运行。可以展开「GPT-SoVITS 本机参考录音」检查服务状态。在最初的启动窗口按 Ctrl+C 停止本机服务。

本机女声默认使用轻柔清晰预设。启动本机引擎后，可以从「声音库 → 我的声音」设置参考录音，也可在「标注互译」中直接展开「GPT-SoVITS 本机参考录音」。选择音色后添加自己有权使用的 3–10 秒清晰粤语录音，并填写与录音一致的粤语原文。「用本机音色试读」可将发音对照样句填入「标注互译」供试听。录音和推理在本机处理。Android 使用应用内置音频。

网页标注和本机合成共用 `assets/pronunciation.js` 中的课程词组读音。升级后需重启本机语音服务以加载读音修正。批量更换课程音频前，请让粤语母语者用「发音对照」审听样音。

如需在另一台 Windows 电脑安装，使用 Python 3.10、FFmpeg 和 Visual Studio 的 C++ 构建工具，在项目目录运行 `powershell -ExecutionPolicy Bypass -File .\sovits\setup.ps1 -BasePython <python.exe的路径>`。脚本下载固定版本的源码、依赖和预训练模型，运行文件和日志位于 `build/sovits`。启动时使用 V2 粤语模型的 CPU 推理。[GPT-SoVITS 中文文档](https://gpt-sovits.atomgit.com/cn/index.html)

## 标注与互译

- 粤拼标注用 [CanCLID ToJyutping 的 JavaScript 版 3.1.1](https://github.com/CanCLID/to-jyutping) 离线处理，逐字显示读音、多音字候选及未找到读音的字。课程读音与内置音频保持一致。
- 普通话和粤语互译使用本地日常口语词句库，并用 [opencc-js 1.0.5](https://github.com/nk2028/opencc-js) 处理简繁输入。结果会标出未匹配片段。适合常用短句，长段文字的语序和语义需要自行核对。
- 点「朗读」可离线听粤语译文或粤语原文，支持男女声和三档语速。内置朗读按 ToJyutping 选中的读音拼接音节。Android 通过系统 PCM 输出播放，浏览器播放时做温和均衡。没有找到读音的字会跳过。
- 第三方发行包的许可证保存在 `assets/vendor`，也随网页版和 Android 包提供。

## 课程

| 阶段 | 内容 |
| --- | --- |
| 初级 | 从零学粤拼、听清 19 个声母、听辨韵母和韵尾、认识九声六调、拼读和听写、初次见面、礼貌用语、饮茶点单、数字与买东西 |
| 中级 | 出门问路、约时间、交通出行、过去经历、开口求助 |
| 高级 | 表达意见、说明原因、句末语气、委婉协商、讲故事 |

共 19 节主题课、3 个阶段挑战、104 张练习卡片。所有课程和挑战都可从「学习路线」或「自由练习」直接进入。新学员默认从粤拼起步，升级后已通关「初次见面」的学员可继续原路线，也可以自由补学粤拼。起学等级用于推荐下一课。

粤拼入门参照[粤语拼音网的入门指南](https://cantonesepinyin.com/guide)和[香港语言学学会粤拼方案](https://jyutping.org/yue_hans/jyutping/)。点读使用内置合成音节库，支持男女声和三档语速。韵母示范包括 2018 年增补的 a 和 oet，少见的 um、up 在说明中列出。拼读课配有听音选粤拼练习。

题型包括粤拼声调、读句辨义、听力理解、情景选句和词块组句。可在学习路线或课前选择难度。

| 难度 | 达标分数 | 普通闯关规则 |
| --- | --- | --- |
| 轻松 | 60% | 选择题 3 个选项，可以答完全部题目 |
| 标准 | 75% | 选择题 4 个选项，3 颗心 |
| 挑战 | 85% | 选择题 4 个选项，2 颗心，读句辨义时隐藏粤拼提示 |

错题复习可以答完全部题目，答对后从错题本移出。经验值和连续学习天数按设备本地日期累计。

「认识九声六调」在六张声调练习卡之外，加入三个入声例字和五组可离线跟读的顺口溜。入声采用粤拼的 1、3、6 调号。参照[香港语言学学会粤语拼音方案](https://lshk.org/jyutping-scheme/)和[香港中文大学声调对照表](https://humanum.arts.cuhk.edu.hk/Lexis/lexi-mf/tones.php)。

## 构建与验证

使用 JDK 17、Android SDK Platform 35、Build Tools 35.0.0、Python 3、FFmpeg、Node.js 和 TypeScript。可通过环境变量 `JAVA_HOME` 和 `ANDROID_SDK_ROOT` 指定工具路径。构建脚本优先使用本机语音工具目录里的 FFmpeg，也可传入 `-Ffmpeg` 指定路径。Android 网页脚本编译为 ES2018，构建时可用 `-TypeScript` 指定 `typescript.js` 的路径。

```powershell
.\build.ps1
node .\tests\browser.cjs --android-assets
```

构建脚本会生成并验证签名 APK。同一安装包的后续更新需要保留本地 `.signing` 中的签名材料。浏览器测试可接收 Chrome 可执行文件路径作为第一个参数，测试截图保存在 `build`。

本机模型就绪后，可运行 `node .\tests\browser.cjs --local` 验证生成、播放和 WAV 导出。

修改网页或课程后，运行 `python build_pc.py <ffmpeg.exe>` 重新生成电脑版的 `assets/index.html`。Android 和电脑版共用 `index.template.html`，Android 构建脚本会打包模板、脚本、系统 PCM 输出所需的音频和备用 MP3。

基础离线音频可按课程粤拼用 [eSpeak NG](https://github.com/espeak-ng/espeak-ng) 在本地生成。更新例句或歌词后，可用 `python generate_audio.py <eSpeak目录> <ffmpeg.exe>` 重建基础音频。生成工具依赖 Node.js、NumPy、包含粤拼语音数据的 eSpeak NG DLL（例如 [espeakng-loader 0.2.4](https://pypi.org/project/espeakng-loader/0.2.4/) Windows wheel）及支持 libmp3lame 的 FFmpeg。

`sovits/prebuild_audio.py` 保留了旧版课程预制流程。该脚本的 `publish` 发布旧版男女声素材。

更新轻柔清晰女声时，启动新版模型后运行 `sovits/prebuild_soft_female.py`，审听生成结果后加 `--publish` 发布三档语速。仅更新五组顺口溜时，生成和发布都可加 `--mnemonics`。

重新制作六声调示范和女声音节库时，在本机模型环境运行 `sovits/prebuild_soft_tones.py` 生成素材，再加 `--publish` 校准音高并写入六张卡片、练习歌和音节库。先用 `generate_reading.py` 重建基础音节库，可重新应用全部女声音色处理。

更新 ToJyutping 数据后，用 `python generate_reading.py <eSpeak目录>` 重新生成自由文本朗读用的音节库。

粤拼入门的轻柔女声使用同一份本机 GPT-SoVITS 参考录音。在模型环境运行 `sovits/prebuild_soft_tones.py --jyutping` 预制音节，再加 `--publish` 写入音节库。模型缺少对应音素的少见韵母，用同一女声的韵腹和韵尾制作示范。
## Microsoft 在线朗读 · 1.0.34

学习页「标注互译」的「新文字朗读方式」新增 **Microsoft 在线合成（新文字）**，选择时自动切换到微软音色，可选 WanLung 男声、HiuMaan 女声与三档语速。课程和已收录的词句仍优先播放包内录音，九声六调及粤拼中的校对素材不被在线结果替换。

- 电脑：双击 `启动微软在线合成.cmd`，在启动器打开的页面使用。无需启动 GPT-SoVITS；保留现有本机合成启动器与本地模型。
- 安卓：安装 `release/吉吉国王学粤语-1.0.34.apk`，通过原生 TLS/WebSocket 直接合成并使用 MediaPlayer 播放；不依赖电脑、系统 TTS 或 WebView 跨域访问。
- 首次生成新文字需要联网，文稿会发送至微软；同文字、音色、语速的结果缓存在当前设备。网络失败会显示原因并尝试内置离线音色。停止、切页或修改设置会取消当前播放。
- 在线合成不会强制使用标注的粤拼；发音教学继续使用已有校对音库。在线新结果不会自动写入课程或标记审核通过。
- Android 的轻量依赖固定在 `libs/`，构建会验证 `checksums.json`；源码中的 `EdgeToken.java` 根据 edge-tts 7.3.1 的协议适配，保留 LGPL 许可证及来源。`prepare_microsoft_android.py` 用于首次准备依赖和同步协议常量。
- 检查脚本：`tests/verify-microsoft.cjs` 验证桌面真实缓存音频播放、离线优先、失败回退及 Android 桥接契约；`tests/MicrosoftSpeechHarness.java` 直接测试 Android 使用的 Java 传输。桥接模拟和桌面 JVM 测试不代表华为真机验证。

