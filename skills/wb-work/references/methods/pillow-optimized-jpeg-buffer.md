<!-- sn-method {"schema_version":"MethodMetadata/v1","category":"engineering","topic":"pillow-optimized-jpeg-buffer","scope":"global","repo":null,"basis":[],"body_hash":"df8a594e98991a418a5e63ac866b69194c5022390d2b688d66500fc0c6b22733","recorded_at":"2026-10-29T05:17:32.642Z","sources":[{"host":"import","session_id":"hermes:hermes-engineering/references/pillow-optimized-jpeg-buffer.md"}]} -->
# 保持 JPEG 编码参数修复 Pillow 优化编码缓冲不足

Pillow 在 quality=92、subsampling=0、optimize=True 下处理高复杂度图片出现 Suspension not allowed here 或 broken data stream when writing image file 时，用真实像素复现、核对当前编码器缓冲估算，在不降质或缩尺寸的前提下调整缓冲并验证恢复。

## When to Use
已授权实现或修复 JPEG 压缩，真实复现优化编码失败，且需保持原质量、4:4:4 和尺寸。

## When Not to Use
未定位的图片解码、权限、磁盘空间或网络失败；不要仅凭错误字样调整全局参数，不用于强制逐张满足字节硬上限。

## Preconditions
- 使用已安装 Pillow 和真实编码路径，不安装新依赖或用替身替代编码器。
- 先核对当前版本的 JpegImagePlugin._save 与 ImageFile._save；后续版本可能已经修正缓冲策略。
- 确认调用方允许保存有损 JPEG；透明像素需独立确定保留 PNG 或合成底色的要求。

## Procedure
1. 以确定性的高复杂度 RGB 像素复现，例如 random.Random(0).randbytes 生成 900×900×3 像素，直接保存 quality=92、subsampling=0、optimize=True。
2. 检查真实 Pillow 源码：已验证的 12.3.0 对 quality<95 的优化缓冲仅估为 width×height，4:4:4 输出可能超过它；ImageFile._save 采用 MAXBLOCK 与该估值的较大值。
3. 若当前版本仍存在该原因，通过单一 JPEG 保存函数，在同一进程锁内保存原 ImageFile.MAXBLOCK，临时设为 max(原值, width×height×4)，按原编码参数保存，并用 finally 恢复。
4. 不要因编码失败静默关闭 optimize、降低 quality、改 subsampling 或缩尺寸；BytesIO 在已验证版本中同样失败，不是该问题的替代修复。
5. 用代表性旧图片逐张比较修改前后的 JPEG SHA-256，并用高复杂度图验证大于 1 MB 的合法结果仍保持原尺寸。

## Pitfalls
- MAXBLOCK 是进程全局状态：锁只协调经过该包装函数的调用，外部 Pillow 调用可能临时看到更大的缓冲；不得宣称实现了进程范围隔离。
- 原尺寸编码有内存成本，保留 Pillow 自带像素限制，不为压缩绕过解码保护。
- JPEG 保留分辨率不等于无损；透明 PNG 可能大于体积软目标，不据此强制改格式。
- 本方法不自动处理部分写入文件或放宽调用方的恢复、覆盖契约。

## Verification
1. 高复杂度真实编码成功，输出尺寸不变、JPEG 色度采样为 0，且可正常解码。
2. 成功后和真实文件写入失败后，MAXBLOCK 均恢复到原值。
3. 既有有效样本的旧方案输出 SHA-256 不变。
4. 调用方包级校验、原图 SHA-256 和旧快照恢复检查仍通过；不把离线编码验证宣称为远端下载验证。

## Evidence
- 本地 Pillow 12.3.0 的 PIL/JpegImagePlugin.py 与 PIL/ImageFile.py 已核对缓冲估算逻辑；900×900 RGB 噪声在普通文件和 BytesIO 均复现同一错误。
- lark-ability/lib/lark_ability/downloads.py 的 save_jpeg 使用保持参数的受锁缓冲调整；tests/test_documents.py 实测高复杂度图输出超过 1 MB，且成功及关闭文件写入失败后恢复全局配置。
- 35 张已有图片的 fit 编码结果与修改前实现逐张 SHA-256 一致。方法来源仓库不在当前项目内，因此不绑定当前 PRD Split 的依据文件；复用前重新核对目标 Pillow 和实现。
