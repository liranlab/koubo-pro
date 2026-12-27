# DBSkill 接入

基础剪辑已包含 [dbs-video-pause](https://github.com/dontbesilent2025/dbskill/tree/d102fa09dabe5cb7f547c8bf7918c6d6e727cd12/skills/dbs-video-pause) 的 scripts/cut.py 和[原许可](../scripts/vendor/dbs-video-pause/LICENSE)。预检执行两次 dry-run，保留原片秒数供审听。感谢 dontbesilent。

其余六个模块需自选安装，本仓库只提供接入代码。请从[原仓库](https://github.com/dontbesilent2025/dbskill)获取，阅读其使用条款。适配参考版本为 `d102fa09dabe5cb7f547c8bf7918c6d6e727cd12`。不同版本的参数和输出文件可能有变化。把环境变量指向已安装且可信的 skills 目录。

```powershell
$env:KOUBO_DBS_SKILLS = (Resolve-Path '.\dbskill\skills').Path
python -B -X utf8 $s doctor
```

| 可选模块 | 按需使用 |
| --- | --- |
| dbs-script-flow | 对照逐字稿检查重录、衔接和论述跳跃 |
| dbs-content-risk-check | 核对数字、承诺、授权和隐私，标出需复核的位置 |
| dbs-video-navigation | 在定稿字幕基础上制作章节导航 |
| dbs-video-info-overlay | 在留白区补充信息，可选对话示例 |
| dbs-title-cover-intro | 结合受众和原话准备封面文案、标题与开场 |
| dbs-social-data | 仅在明确授权时分析指定链接或账号数据，先确认接口权限和费用 |

文本任务按所选模块的 SKILL.md 执行。doctor 只检查可选模块入口是否存在。请另行核对对应运行依赖。默认剪辑不调用外部账号或付费接口。

## 可选图层示例

先完成主流程，把下面内容按真实原速视频的时间和内容修改后保存为 UTF-8 的 layers.json。只需一类时删掉另一项。章节从 0 秒开始，时码递增。对话不重叠，单条至少 0.8 秒，示例内容不能当作真实客户记录。

```json
{
  "chapters": [[0, "提出问题"], [2.5, "给出方法"]],
  "chats": [[0.2, 2.2, "示例", "怎样剪掉长停顿？"]]
}
```

在操作手册同一个 PowerShell 会话中执行。

```powershell
python -B -X utf8 "$dir/layers.py" "$job/输出_01" "$job/layers.json" "$job/图层_01"
```

章节渲染使用原模块的运行环境和 [nav-style.json](nav-style.json) 中的系统字体文件名。对话气泡另需 Node.js、可由脚本解析的 playwright 包及其 Chromium 浏览器，可用 KOUBO_CHROME 指定兼容的浏览器。检查输出 layered.mp4 和 layered.srt，只生成叠加版原速文件，保留原来的纯字幕版本。可选图层不在基础自检覆盖范围内。
