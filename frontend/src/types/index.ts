export interface Photo {
	file: File;
	url: string; // lets the page show the file
}

export interface SegmentClass {
	name: string;
	color: string; // like "#06e6e6"
	percent: number; // share of the photo
}

export interface SegmentationResult {
	mask: string; // PNG as a data URL
	height: number;
	width: number;
	classes: SegmentClass[]; // largest first
	model: string;
	imageName: string; // added by the page
}
