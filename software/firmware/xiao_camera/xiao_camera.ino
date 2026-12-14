#include <WiFi.h>
#include <esp_camera.h>
#include <esp_http_server.h>

#include "secrets.h"

constexpr uint16_t STREAM_PORT = 81;
constexpr char STREAM_BOUNDARY[] = "--frame\r\n";
httpd_handle_t streamServer = nullptr;

esp_err_t initCamera() {
    camera_config_t config = {};
    // XIAO ESP32-S3 Sense camera connector pinout (Seeed/Espressif).
    config.pin_pwdn = -1;
    config.pin_reset = -1;
    config.pin_xclk = 10;
    config.pin_sccb_sda = 40;
    config.pin_sccb_scl = 39;
    config.pin_d7 = 48;
    config.pin_d6 = 11;
    config.pin_d5 = 12;
    config.pin_d4 = 14;
    config.pin_d3 = 16;
    config.pin_d2 = 18;
    config.pin_d1 = 17;
    config.pin_d0 = 15;
    config.pin_vsync = 38;
    config.pin_href = 47;
    config.pin_pclk = 13;
    config.xclk_freq_hz = 20000000;
    config.ledc_timer = LEDC_TIMER_0;
    config.ledc_channel = LEDC_CHANNEL_0;
    config.pixel_format = PIXFORMAT_JPEG;
    config.frame_size = FRAMESIZE_VGA;
    config.jpeg_quality = 12;
    config.fb_count = 2;
    config.fb_location = CAMERA_FB_IN_PSRAM;
    config.grab_mode = CAMERA_GRAB_LATEST;
    return esp_camera_init(&config);
}

esp_err_t streamFrames(httpd_req_t *request) {
    httpd_resp_set_type(request, "multipart/x-mixed-replace; boundary=frame");
    httpd_resp_set_hdr(request, "Cache-Control", "no-store");

    while (WiFi.status() == WL_CONNECTED) {
        camera_fb_t *frame = esp_camera_fb_get();
        if (frame == nullptr) {
            Serial.println("Camera frame capture failed");
            return ESP_FAIL;
        }

        char header[96];
        const int headerLength = snprintf(
            header, sizeof(header), "%sContent-Type: image/jpeg\r\nContent-Length: %zu\r\n\r\n",
            STREAM_BOUNDARY, frame->len
        );
        esp_err_t result = httpd_resp_send_chunk(request, header, headerLength);
        if (result == ESP_OK) {
            result = httpd_resp_send_chunk(
                request, reinterpret_cast<const char *>(frame->buf), frame->len
            );
        }
        esp_camera_fb_return(frame);
        if (result == ESP_OK) {
            result = httpd_resp_send_chunk(request, "\r\n", 2);
        }
        if (result != ESP_OK) {
            return result;
        }
    }
    return ESP_FAIL;
}

esp_err_t startStreamServer() {
    httpd_config_t config = HTTPD_DEFAULT_CONFIG();
    config.server_port = STREAM_PORT;
    config.send_wait_timeout = 3;
    const httpd_uri_t route = {"/stream", HTTP_GET, streamFrames, nullptr};

    esp_err_t result = httpd_start(&streamServer, &config);
    if (result == ESP_OK) {
        result = httpd_register_uri_handler(streamServer, &route);
        if (result != ESP_OK) {
            httpd_stop(streamServer);
            streamServer = nullptr;
        }
    }
    return result;
}

bool cameraReady = false;

void setup() {
    Serial.begin(115200);
    delay(1500);
    if (!psramFound()) {
        Serial.println("PSRAM unavailable. Select OPI PSRAM and upload again.");
        return;
    }
    const esp_err_t result = initCamera();
    if (result != ESP_OK) {
        Serial.printf("Camera initialization failed: %s\n", esp_err_to_name(result));
        return;
    }
    cameraReady = true;

    WiFi.mode(WIFI_STA);
    WiFi.setAutoReconnect(true);
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
    Serial.println("Connecting camera to Wi-Fi...");
}

void loop() {
    static bool announced = false;
    delay(1000);
    if (!cameraReady) {
        return;
    }
    if (WiFi.status() != WL_CONNECTED) {
        if (announced) {
            Serial.println("Wi-Fi disconnected; waiting to reconnect...");
            announced = false;
        }
        return;
    }
    if (streamServer == nullptr) {
        const esp_err_t result = startStreamServer();
        if (result != ESP_OK) {
            Serial.printf("Stream server failed to start: %s\n", esp_err_to_name(result));
            return;
        }
    }
    if (!announced) {
        Serial.printf("Camera stream: http://%s:%u/stream\n", WiFi.localIP().toString().c_str(), STREAM_PORT);
        announced = true;
    }
}
