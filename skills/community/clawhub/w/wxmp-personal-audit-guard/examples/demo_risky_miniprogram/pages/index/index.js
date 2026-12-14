Page({
  onLoad() {
    // 坑：首页刚打开未体验功能即强制调用登录
    wx.login({ success() {} });
  },
  onQueryModel() {
    // 坑：个人主体直连外部大模型 API
    wx.request({
      url: "https://api.openai.com/v1/chat/completions",
      method: "POST"
    });
  },
  onCopySummary() {
    wx.setClipboardData({ data: "预算估算结果" });
  },
  onSavePoster() {
    // 提示：可改用免权限 wx.showShareImageMenu
    wx.saveImageToPhotosAlbum({ filePath: "/tmp/poster.png" });
  }
});
