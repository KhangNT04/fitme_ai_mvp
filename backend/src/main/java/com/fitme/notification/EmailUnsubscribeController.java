package com.fitme.notification;

import com.fitme.common.dto.ApiResponse;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

@RestController
@RequestMapping("/api/v1/email")
@RequiredArgsConstructor
public class EmailUnsubscribeController {

    private final EmailUnsubscribeService unsubscribeService;

    @GetMapping("/unsubscribe")
    public ApiResponse<Map<String, String>> unsubscribeGet(@RequestParam(required = false) String token) {
        return result(token);
    }

    @PostMapping("/unsubscribe")
    public ApiResponse<Map<String, String>> unsubscribePost(@RequestParam(required = false) String token) {
        return result(token);
    }

    private ApiResponse<Map<String, String>> result(String token) {
        boolean applied = unsubscribeService.unsubscribe(token);
        String message = applied
                ? "Bạn đã hủy nhận email nhắc nhở từ FitMe AI."
                : "Yêu cầu đã được ghi nhận.";
        return ApiResponse.ok(Map.of("unsubscribed", String.valueOf(applied), "message", message));
    }
}