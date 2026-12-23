import type { LucideIcon } from "lucide-react";

export interface ModelOption {
	id: string;
	name: string;
	description: string;
	icon?: LucideIcon;
}

export interface SegmentClass {
	name: string;
	color: string; // like "#06e6e6"
	percent: number; // share of the photo
}

export interface SegmentationResult {
	success: boolean;
	mask: string; // blob URL for PNG
	overlay?: string; // blob URL for overlay PNG (if requested)
	original?: string; // blob URL for original (if requested)
	height: number;
	width: number;
	classes: SegmentClass[]; // largest first
	model: string;
	imageName: string; // added client-side
}

export interface UploadError {
	type: "size" | "format" | "network" | "unknown";
	message: string;
	details?: string;
}

export type AppState = "upload" | "processing" | "results" | "error";
