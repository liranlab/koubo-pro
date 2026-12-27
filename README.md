# Koubo Pro · 中文口播精剪

把一镜到底的竖屏口播剪成节奏自然、带字幕的短视频。适合单人近景、固定机位的中文讲解、知识分享和问答。使用 Codex 协助听审与编排，Windows 本地脚本执行剪辑。

**试着这样说**

> 用 $koubo-pro 剪「今天的分享.mp4」。去掉重录、长停顿和没意义的嗯啊，留住短换气。这条化了淡妆，拍摄时开了美颜。用白字黑边单行字幕，保留原声，先给我看手机预览。

## 安装

将这段话发给 Codex。

```text
请从 https://github.com/liranlab/koubo-pro 安装 skills/koubo-pro 到我的个人技能目录（Windows 默认按当前 Codex 文档使用 %USERPROFILE%\.agents\skills\；已有可用版本则先确认实际位置，不重复安装）。检查安装目录中是否有 SKILL.md，运行 scripts/studio.py doctor 检查本机环境，再用 scripts/smoke_test.py 做一次自检。告诉我如何确认新会话可以找到 koubo-pro。不要读取我的视频。
```

也可以下载本仓库 ZIP 并解压，把里面的 `skills/koubo-pro` 整个文件夹复制到 `%USERPROFILE%\.agents\skills\`（PowerShell 中对应 `$HOME/.agents/skills`，这是[当前 Codex 官方文档](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills)的个人技能目录）。确保文件位于 `koubo-pro\SKILL.md`，不要多套一层文件夹。已有同名安装时先确认实际目录并备份，不要重复安装或迁移已经可用的版本。

打开新 Codex 会话，在技能选择器中确认可以找到 `koubo-pro`，再用 `@koubo-pro`（桌面应用的技能选择器）或 `$koubo-pro`（Codex CLI）调用。如果没有出现，检查 `SKILL.md` 的路径并重启 Codex。

## 环境与自检

- 已测试 Windows x64、Python 3.11、FFmpeg 8 完整版和 ffprobe。需要 .NET Framework 4.x 自带的 64 位 C# 编译器。将 python、ffmpeg、ffprobe 放入 PATH。
- 默认字体为 Microsoft YaHei，可用环境变量 `KOUBO_FONT` 指定有使用权限的中文字体族。仓库不附字体、模型、可执行文件或视频。
- 基础脚本只用 Python 标准库。可选本地转写需要另装 faster-whisper，并提供已下载的模型目录。也可以结合已有逐字稿和原声制作剪辑表。

安装后打开 PowerShell，在实际安装目录中执行首次自检（若已有其他安装目录，请将 `$skill` 改成实际路径）：

```powershell
$skill = Join-Path $HOME '.agents/skills/koubo-pro'
if (-not (Test-Path (Join-Path $skill 'SKILL.md'))) { throw '未找到 SKILL.md，请检查安装位置。' }
python -B -X utf8 (Join-Path $skill 'scripts/studio.py') doctor
if ($LASTEXITCODE -ne 0) { throw 'doctor 未通过，请先解决环境问题。' }
python -B -X utf8 (Join-Path $skill 'scripts/smoke_test.py')
```

先确认 doctor 检查结果，再运行 smoke test。自检在临时目录生成 4 秒测试画面和带停顿的音频，验证气口检测、字幕、音画同步和导出，不需要读取个人视频。看到 PASS 后再试自己的素材；PASS 不代表真实妆容或完整语义剪辑效果已验收。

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
