# macOS 本地构建（Apple Silicon）

使用原生 arm64 Python 3.12，在仓库根目录执行。下载依赖和模型需要联网，运行时离线分析。

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-macos.txt
python tools/macos_models.py
./build-macos.sh
```

模型脚本按 [来源说明](../ai/SOURCES.txt) 下载四个 ONNX 文件，并按仓库清单核对 SHA-256。已有文件校验失败时会停止，保留原文件。Mac 使用原生 ONNX Runtime，无需 Windows 离线包。

构建脚本检查应用签名并运行内置自测，成功后在 `dist/` 生成 PixSort.app 和 DMG。打开 DMG，把应用拖入 Applications。此构建只使用本地临时签名，未经 Apple 公证，其他 Mac 可能阻止打开。公开分发前需另行处理 Developer ID 签名、公证与品牌授权。

选片数据和备份位于 `~/Library/Application Support/PixSort/` 的 Data 和 Backup 子目录。缩略图位于 `~/Library/Caches/PixSort/`。备份不含原片。

### 轻量版

运行 `./build-macos.sh lite` 可跳过模型下载步骤，生成文件名带 Lite 的 DMG。轻量版不打包 ONNX Runtime 或模型，保留照片浏览、手动评分、分组和导出，不生成新的 AI 识别结果。完整版使用 `./build-macos.sh full`，需要先运行模型下载脚本。两版应用同名且共用选片数据，安装时请选其中一个。

### GitHub Actions 发布

发布形如 `v1.2.3` 的 GitHub Release 时，macOS Release 工作流会从对应标签构建 Apple Silicon 完整版。请先更新 version.py，使版本号与标签一致。仅推送标签或合并 PR 不会发布。通过默认 GITHUB_TOKEN 创建的 Release 通常不会触发后续工作流，此时可手动运行。

已有可编辑的 Release 可从 Actions → macOS Release → Run workflow 选择 main，输入完整标签（如 `v1.1.1`）补包。原始 v1.1.1 标签没有 Mac 支持，因此仅手动补发该版本时使用 PR #1 的合并提交 `734b4aa`。请在该版本发布说明中注明此源码差异和应用未经 Apple 公证。

构建通过后会追加 DMG、独立 SHA-256 校验文件和源码提交号文件。不会替换同名附件或修改 Windows 校验清单。若上传失败，请检查 Actions 日志和已有附件。构建产物在 Actions 中保留 7 天。仓库需允许 Actions 运行并允许发布任务写入 contents。
