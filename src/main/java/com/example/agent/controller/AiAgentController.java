package com.example.agent.controller;

import com.example.agent.dto.AgentChatRequest;
import com.example.agent.dto.ApiResponse;
import com.example.agent.dto.BuildRagRequest;
import com.example.agent.dto.ProjectAnalyzeRequest;
import com.example.agent.service.PythonAiServiceClient;
import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestPart;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;
import reactor.core.publisher.Mono;

import javax.validation.Valid;
import java.util.Map;

@RestController
@RequestMapping("/api")
public class AiAgentController {

    private final PythonAiServiceClient aiServiceClient;

    public AiAgentController(PythonAiServiceClient aiServiceClient) {
        this.aiServiceClient = aiServiceClient;
    }

    @PostMapping("/chat")
    public Mono<ApiResponse<Map<String, Object>>> chat(@Valid @RequestBody AgentChatRequest request) {
        return aiServiceClient.postJson("/chat", request)
                .map(ApiResponse::success);
    }

    @PostMapping("/rag/build")
    public Mono<ApiResponse<Map<String, Object>>> buildRag(@Valid @RequestBody BuildRagRequest request) {
        return aiServiceClient.postJson("/build-rag", request)
                .map(ApiResponse::success);
    }

    @PostMapping(value = "/upload/pdf", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public Mono<ApiResponse<Map<String, Object>>> uploadPdf(@RequestPart("file") MultipartFile file) {
        return aiServiceClient.uploadPdf(file)
                .map(ApiResponse::success);
    }

    @PostMapping("/rag/chat")
    public Mono<ApiResponse<Map<String, Object>>> ragChat(@Valid @RequestBody AgentChatRequest request) {
        return aiServiceClient.postJson("/rag-chat", request)
                .map(ApiResponse::success);
    }

    @PostMapping("/agent/chat")
    public Mono<ApiResponse<Map<String, Object>>> agentChat(@Valid @RequestBody AgentChatRequest request) {
        return aiServiceClient.postJson("/agent-chat-v2", request)
                .map(ApiResponse::success);
    }

    @PostMapping("/project/analyze")
    public Mono<ApiResponse<Map<String, Object>>> analyzeProject(@Valid @RequestBody ProjectAnalyzeRequest request) {
        return aiServiceClient.postJson("/analyze-project", request)
                .map(ApiResponse::success);
    }
}
