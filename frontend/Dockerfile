# frontend/Dockerfile

# Use an official Nginx image as a base
FROM nginx:alpine

# Remove default Nginx configuration
RUN rm /etc/nginx/conf.d/default.conf

# Copy custom Nginx configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Copy the frontend files into the Nginx web root
COPY . /usr/share/nginx/html

# Expose port 80 for Nginx
EXPOSE 80

# Command to start Nginx (default for nginx image)
CMD ["nginx", "-g", "daemon off;"]