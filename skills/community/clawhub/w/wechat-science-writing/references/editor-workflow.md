# WeChat Draft Editor Workflow

Use a browser automation tool available in the current environment. Treat the WeChat editor as a live external system. If no browser tool is available, stop after producing Markdown, cover, and segment JSON.

## 1. Resolve the tab and login

1. Inspect the current browser tabs and prefer the selected WeChat editor tab.
2. Check the URL for a current `token`.
3. If the page shows `登录超时`, open the login page, make the browser visible, save a QR screenshot when supported, and ask the user to scan it. Stop until login is confirmed.

Do not store credentials.

## 2. Resolve the draft

An editor URL containing `isNew=1` is blank. After the first auto-save, the URL usually changes to include `appmsgid`.

For a known draft, navigate to:

```text
https://mp.weixin.qq.com/cgi-bin/appmsg?t=media/appmsg_edit&action=edit&reprint_confirm=0&timestamp=<current>&type=77&appmsgid=<id>&token=<current-token>&lang=zh_CN
```

## 3. Fill title and body

1. Re-read the current page state.
2. Scroll to the editor top.
3. Focus the visible title area and enter the title.
4. Focus the article body editor.
5. Paste each prepared HTML segment in order.
6. Move the caret to the end before each image insertion.

When the editor exposes multiple `.ProseMirror` elements, identify the article body by its visible position and content rather than assuming a fixed index.

## 4. Insert figures

For each image:

1. Put the caret at the intended insertion point.
2. Click the visible `图片` control.
3. Choose `选择文件` or the current visible upload action.
4. Open a file chooser event before clicking when the automation tool supports it.
5. Set the local image file.
6. Wait for upload completion.
7. Verify the body image count increased.
8. Paste the next HTML segment.

Use the visible upload menu when hidden file inputs are unreliable.

## 5. Set summary

Find the summary field and set the prepared text. Keep it under 120 characters.

## 6. Set cover

Use the account's existing cover flow:

1. Open the cover area.
2. Upload the prepared cover or select a body image when that is the available workflow.
3. Crop only when necessary.
4. Confirm the preview.
5. If a temporary body image was used for the cover, remove it from the body afterward.

Never leave a cover-only image in the article body.

## 7. Save and verify

1. Find and click `保存为草稿`.
2. Wait for a success state or history entry.
3. Capture a screenshot when the browser tool supports it.
4. Verify title, summary, body order, image count, and cover.

Do not click `发表` unless the user explicitly requested public publishing and confirmed at action time.

## Failure Handling

- Re-read page state after every modal or navigation.
- Do not reuse stale element indices.
- If a tab is missing, open a fresh editor tab from the current account session.
- If multiple editor tabs exist, act only on the explicitly selected target.
- Screenshots may be clipped; verify with page structure as well as appearance.
- If an upload fails, retry through the visible upload control.
- If login or upload cannot be completed, stop and preserve the prepared files.
