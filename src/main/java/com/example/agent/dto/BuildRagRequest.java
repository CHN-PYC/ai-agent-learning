package com.example.agent.dto;

import javax.validation.constraints.NotBlank;

public class BuildRagRequest {

    @NotBlank(message = "file_path cannot be blank")
    private String file_path;

    public String getFile_path() {
        return file_path;
    }

    public void setFile_path(String file_path) {
        this.file_path = file_path;
    }
}
