FROM nginx:alpine

# 移除預設設定
RUN rm /etc/nginx/conf.d/default.conf

# 複製 nginx 設定
COPY nginx.conf /etc/nginx/conf.d/default.conf

# 複製前端檔案到 nginx 根目錄
COPY static /usr/share/nginx/html/static
COPY templates /usr/share/nginx/html

# 暴露端口
EXPOSE 80

# 啟動 nginx
CMD ["nginx", "-g", "daemon off;"]
