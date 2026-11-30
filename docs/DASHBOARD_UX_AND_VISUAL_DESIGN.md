# BasketIQ — Dashboard UX & Light-Mode Visual Design System

## 1. Visual Grammar & Projector Legibility
Designed explicitly for dual usage: quiet desk research analysis and live overhead faculty projector demonstrations (`1366×768` & `1920×1080`).

- **Surface Hierarchy (Warm Analytical Light Mode):** Canvas `#FAFAF5`, Elevated Surfaces `#FFFFFF`, Subtle Cream Containers `#F4F2EA`, Hairline Borders `#E5E7E3` — avoids dark-mode projector glare washout except inside dedicated `PresentationModeModal` cinema slides.
- **Brand Anchors:** Deep Forest Ink `#10271F`, Secondary Interactive Forest `#1B4D3E`, Energetic Lime Accent `#A3E635` (active badges & focus indicators), Semantic Amber `#B45309` for methodological/caveat banners.
- **Typography:** `Plus Jakarta Sans` with `tabular-nums` utility across every numeric table cell, confidence interval, and p-value so digits stay aligned during live filtering.
- **Accessibility & Navigation:** `AdminDashboardPage` sidebar occupies `lg:col-span-3` (desktop rail without label ellipsis clipping) collapsing cleanly to horizontally scrollable navigation on mobile (`390×844` verified with `0px` horizontal overflow).
