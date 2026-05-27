package com.example.agent.dto;

public class ProjectAnalyzeRequest {

    private String directory = ".";
    private Integer max_depth = 4;

    public String getDirectory() {
        return directory;
    }

    public void setDirectory(String directory) {
        this.directory = directory;
    }

    public Integer getMax_depth() {
        return max_depth;
    }

    public void setMax_depth(Integer max_depth) {
        this.max_depth = max_depth;
    }
}
