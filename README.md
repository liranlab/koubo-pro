# Koubo Pro · 中文口播精剪

把一镜到底的竖屏口播剪成节奏自然、带字幕的短视频。适合单人近景、固定机位的中文讲解、知识分享和问答。使用 Codex 协助听审与编排，Windows 本地脚本执行剪辑。

**试着这样说**

> 用 $koubo-pro 剪「今天的分享.mp4」。去掉重录、长停顿和没意义的嗯啊，留住短换气。这条化了淡妆，拍摄时开了美颜。用白字黑边单行字幕，保留原声，先给我看手机预览。

## 安装

将这段话发给 Codex。

```text
请从 https://github.com/liranlab/koubo-pro 安装 skills/koubo-pro 到我的个人技能目录，运行 scripts/studio.py doctor 检查本机环境，再用 scripts/smoke_test.py 做一次自检。不要读取我的视频。
```

也可以下载本仓库 ZIP 并解压，把里面的 `skills/koubo-pro` 整个文件夹复制到 `%USERPROFILE%\.codex\skills\`，确保目录下直接有 `SKILL.md`。如有同名版本请先备份。新开会话后用 `$koubo-pro` 调用。

## 环境与自检

- 已测试 Windows x64、Python 3.11、FFmpeg 8 完整版和 ffprobe。需要 .NET Framework 4.x 自带的 64 位 C# 编译器。将 python、ffmpeg、ffprobe 放入 PATH。
- 默认字体为 Microsoft YaHei，可用环境变量 `KOUBO_FONT` 指定有使用权限的中文字体族。仓库不附字体、模型、可执行文件或视频。
- 基础脚本只用 Python 标准库。可选本地转写需要另装 faster-whisper，并提供已下载的模型目录。也可以结合已有逐字稿和原声制作剪辑表。

在解压后的仓库根目录打开 PowerShell。

```powershell
python -B -X utf8 skills/koubo-pro/scripts/studio.py doctor
python -B -X utf8 skills/koubo-pro/scripts/smoke_test.py
```

自检在临时目录生成 4 秒测试画面和带停顿的音频，验证气口检测、字幕、音画同步和导出。看到 PASS 后再试自己的素材。

## 能做什么

| 阶段 | 具体处理 |
| --- | --- |
| 气口与废句 | 对比两档静音检测结果，结合上下文决定哪些换气、拖音、重复和语气词可以删 |
| 字幕 | 用原片秒数记录剪点和字幕，自动换算到成片时间。白字黑边，长句拆分，保留单独 SRT |
| 画面 | 素颜、淡妆、精致妆容、关闭美颜均可指定。可保护相机已有美颜 |
| 交付 | 1080×1920 原速及保音高 1.2 倍速 MP4、两份 SRT、720×1280 手机预览和三张截图 |

默认保留现场原声，不加音效、配乐、花字或顶部图层。气口检测只提供候选。**剪掉哪句、字幕写什么，需要结合原声整理剪辑表**，由 Codex 协助或手工完成。单独执行预检不会生成完整成片。

## 使用边界

适用于 9:16 SDR、单视频轨、单音轨且音画起点对齐的素材。人物定位针对固定机位近景设计，光线和构图变化可能影响结果。自动档根据抽帧估计处理力度，带妆效果请先用短片核对。多人、远景、侧脸较多或原片已有强滤镜时建议关闭美颜。

脚本在本机处理素材。预检和工作目录可能包含原声、截图、字幕和路径，请放在仓库之外。不要将含有隐私的工作目录提交到 GitHub。

- [操作手册与剪辑表示例](skills/koubo-pro/references/workflow.md)
- [DBSkill 来源、可选模块和章节图层](skills/koubo-pro/references/dbskill.md)
- [Codex 执行说明](skills/koubo-pro/SKILL.md)

## 使用与致谢

欢迎下载、安装并使用这个工具剪辑自己的视频。第三方气口检测脚本来自 [dontbesilent2025/dbskill](https://github.com/dontbesilent2025/dbskill)，保留其 [MIT 许可与署名](skills/koubo-pro/scripts/vendor/dbs-video-pause/LICENSE)。该许可仅适用于对应组件。
