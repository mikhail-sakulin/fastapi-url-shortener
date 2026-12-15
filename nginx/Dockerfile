FROM nginx:1.30-alpine

# Очистка рабочей директории конфигов,
# -r - рекурсивно удаляет подпапки и их содержимое.
RUN rm -rf /etc/nginx/conf.d/*

# Копирование Nginx конфигурации
COPY default.conf /etc/nginx/conf.d/default.conf
