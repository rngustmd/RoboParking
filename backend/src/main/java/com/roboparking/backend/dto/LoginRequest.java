package com.roboparking.backend.dto;

import jakarta.validation.constraints.NotBlank;

/** POST /api/residents/login */
public record LoginRequest(@NotBlank String loginId, @NotBlank String password) {}
