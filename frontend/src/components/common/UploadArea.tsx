"use client";

import { ChangeEvent, DragEvent, useRef, useState } from "react";
import Image from "next/image";
import { AlertCircle, Image as ImageIcon, Upload, X } from "lucide-react";

interface UploadAreaProps {
  onFileSelect: (file: File | null) => void;
  selectedFile: File | null;
  previewUrl: string | null;
  disabled?: boolean;
  label?: string;
  accept?: string;
  acceptedExtensions?: string[];
  guidance?: string;
}

export function UploadArea({
  onFileSelect,
  selectedFile,
  previewUrl,
  disabled = false,
  label = "Select carrier image",
  accept = "image/png",
  acceptedExtensions = [".png"],
  guidance = "PNG image · Up to 25 MB",
}: UploadAreaProps) {
  const [isDragging, setIsDragging] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const validateAndProcessFile = (file: File) => {
    setError(null);
    const extension = file.name.slice(file.name.lastIndexOf(".")).toLowerCase();
    if (!acceptedExtensions.includes(extension)) {
      setError(`Supported formats: ${acceptedExtensions.join(", ")}.`);
      return;
    }
    if (file.size > 25 * 1024 * 1024) {
      setError("File size exceeds the 25 MB limit.");
      return;
    }
    onFileSelect(file);
  };

  const handleDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setIsDragging(false);
    if (!disabled && event.dataTransfer.files[0]) validateAndProcessFile(event.dataTransfer.files[0]);
  };

  const handleFileChange = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) validateAndProcessFile(file);
  };

  const handleRemove = () => {
    if (fileInputRef.current) fileInputRef.current.value = "";
    setError(null);
    onFileSelect(null);
  };

  const formatSize = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  };

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <label className="text-[11px] font-semibold uppercase tracking-[0.12em] text-[#c8c8cd]">{label}</label>
        <span className="text-[10px] text-[#77777d]">{guidance}</span>
      </div>

      {!selectedFile ? (
        <div
          role="button"
          tabIndex={disabled ? -1 : 0}
          aria-label={`${label}. Browse or drop a file`}
          onKeyDown={(event) => {
            if (!disabled && (event.key === "Enter" || event.key === " ")) {
              event.preventDefault();
              fileInputRef.current?.click();
            }
          }}
          onDragOver={(event) => {
            event.preventDefault();
            if (!disabled) setIsDragging(true);
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={handleDrop}
          onClick={() => !disabled && fileInputRef.current?.click()}
          className={`flex min-h-[220px] cursor-pointer flex-col items-center justify-center rounded border border-dashed px-5 py-8 text-center transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-[#c58b3a] ${
            isDragging ? "border-[#c58b3a] bg-[#211b12]" : "border-[#3b3b3b] bg-[#0d0d0d] hover:border-[#72552d] hover:bg-[#14120f]"
          } ${disabled ? "cursor-not-allowed opacity-50" : ""}`}
        >
          <input ref={fileInputRef} type="file" accept={accept} className="hidden" onChange={handleFileChange} disabled={disabled} />
          <span className="mb-4 flex h-11 w-11 items-center justify-center rounded border border-[#49402f] bg-[#1a1711] text-[#d6a45c]">
            <Upload className="h-[18px] w-[18px]" strokeWidth={1.7} />
          </span>
          <p className="text-sm text-[#e4e4e7]"><span className="font-medium text-[#d6a45c]">Choose a file</span> or drop it here</p>
          <p className="mt-2 max-w-xs text-xs leading-5 text-[#77777d]">Your original image is processed by the configured forensic service.</p>
        </div>
      ) : (
        <div className="flex items-center justify-between gap-3 rounded border border-[#333] bg-[#141414] p-3">
          <div className="flex min-w-0 items-center gap-3">
            <div className="relative flex h-14 w-14 shrink-0 items-center justify-center overflow-hidden rounded border border-[#333] bg-[#0c0c0c]">
              {previewUrl ? <Image src={previewUrl} alt={`Preview of ${selectedFile.name}`} fill unoptimized className="object-cover" /> : <ImageIcon className="h-5 w-5 text-[#77777d]" />}
            </div>
            <div className="min-w-0">
              <p className="truncate text-sm font-medium text-[#e4e4e7]">{selectedFile.name}</p>
              <p className="mt-1 text-[11px] text-[#85858c]">{formatSize(selectedFile.size)} <span className="px-1 text-[#55555a]">·</span> {selectedFile.type || "File"}</p>
            </div>
          </div>
          <button type="button" onClick={handleRemove} disabled={disabled} aria-label="Remove selected file" className="rounded p-2 text-[#87878e] transition-colors hover:bg-[#222] hover:text-white disabled:opacity-40">
            <X className="h-4 w-4" />
          </button>
        </div>
      )}

      {error && (
        <div role="alert" className="flex items-center gap-2 rounded border border-[#5c3430] bg-[#211311] p-2.5 text-xs text-[#e8a39b]">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}
    </div>
  );
}
