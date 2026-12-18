<!-- sn-method {"schema_version":"MethodMetadata/v1","category":"engineering","topic":"verify-image-consumers-before-format-conversion","scope":"global","repo":null,"basis":[],"body_hash":"3016916883a6ff1026cbf5306a62fecfb95cad58a8befc3c84141163e90e5d2d","recorded_at":"2026-12-16T15:32:33.822Z","sources":[{"host":"import","session_id":"hermes:hermes-engineering/references/verify-image-consumers-before-format-conversion.md"}]} -->
# 先核对图片引用，再验证压缩或格式替换

仓库内的图片与 README 引用的远端图片可能同名。先确认改动会影响哪个资源，再分别按无损压缩或有损转码的标准验收。

## When to Use
需要判断压缩本地图片能否改善文档加载、能否保留原格式缩小文件，或改扩展名后哪些引用需要同步更新。

## When Not to Use
仓库搜索不能证明没有外部消费者；若目标是缩小远端 README 实际下载的资源，仅转换同名本地文件不够。

## Preconditions
- 可读取原图、仓库引用及相关打包配置，并能使用可实际解码图片的本地工具。
- 区分只读评估、保持格式压缩和有损转码；删除原图或修改引用前确认替换范围。

## Procedure
1. 记录原图字节数、格式、尺寸和透明通道。搜索文件名后读取完整引用，区分相对路径与远端 URL；另查打包清单，不把同名命中当成本地使用。
2. 保留原图，先生成候选文件。无损 PNG 优化比较原图与候选的尺寸，并在相同解码像素格式下比较像素数据或其摘要；编码文件本身不要求哈希相同。
3. 允许有损转码时，按本次目标选择质量参数。确认候选的真实格式、尺寸、透明度要求和解码结果；体积达标不等于画质可接受，必要时对照查看文字和细线。
4. 验收后再替换原图，只更新确实指向旧本地路径且在授权范围内的引用。用工作区差异核对改动，并注明压缩率是相对原始文件还是上一步候选计算的。

## Pitfalls
- 能发现 Pillow 软件包不代表其原生解码组件可加载；导入失败不能算像素校验通过。
- 尺寸不变、可解码或 PSNR 较高都不能证明有损 WebP 与原图像素相同。
- 打包清单未列出图片是配置证据，不是对已发布包内容的实测。

## Verification
1. 能说明 README 实际请求哪张图片，以及替换本地文件是否会改变该请求。
2. 无损路径报告字节数变化与解码像素比较结果；有损路径报告格式、尺寸、可解码性和压缩基线，不宣称无损。
3. 最终差异只含预期的图片及必要引用变更。

## Evidence
- 本次搜索到的 README 图片地址是上游 GitHub 的绝对 URL；读取 package.json 的 files 清单未见根目录 banner.png。
- 无损候选从 1229008 降至 1142043 字节。Pillow 因无法导入 _imaging 而未完成比较；后续检查输出两个相同的 SHA-256 摘要，候选仍为 1792 × 592 RGB PNG。
- 以优化后的 1142043 字节 PNG 为基线，转码器输出 56948 字节、1792 × 592 的 VP8 WebP，减少 95.01%。读取工具识别为 image/webp，最终工作区状态仅列出删除 banner.png 和新增 banner.webp。
