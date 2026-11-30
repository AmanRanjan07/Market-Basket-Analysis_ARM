package com.smartgrocery.config;

import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.context.annotation.Configuration;
import lombok.Getter;
import lombok.Setter;

import java.util.List;

@Configuration
@ConfigurationProperties(prefix = "app")
@Getter
@Setter
public class AppProperties {
    private Jwt jwt = new Jwt();
    private Internal internal = new Internal();
    private AiService aiService = new AiService();
    private Razorpay razorpay = new Razorpay();
    private Cors cors = new Cors();

    @Getter @Setter
    public static class Jwt {
        private String secret = "";
        private long expirationMs = 86400000; // 24 hours
    }

    @Getter @Setter
    public static class Internal {
        private String secret = "";
    }

    @Getter @Setter
    public static class AiService {
        private String url = "http://localhost:8000";
    }

    @Getter @Setter
    public static class Razorpay {
        private String keyId = "";
        private String keySecret = "";
        private String webhookSecret = "";
        private boolean simulationEnabled = false;
    }

    @Getter @Setter
    public static class Cors {
        private List<String> allowedOrigins = List.of("http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173");
    }
}
