"use client";

import { useState, useCallback } from "react";
import { Upload, File, CheckCircle, XCircle, Loader2, AlertCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { useToast } from "@/hooks/use-toast";

interface UploadedFile {
  id: string;
  name: string;
  size: number;
  status: "pending" | "uploading" | "success" | "error";
  progress: number;
  message?: string;
}

export function FileUpload() {
  const [files, setFiles] = useState<UploadedFile[]>([]);
  const [isDragging, setIsDragging] = useState(false);
  const { toast } = useToast();

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
  }, []);

  const uploadFile = async (file: File): Promise<void> => {
    const fileId = Math.random().toString(36).substring(7);
    
    // Add file to list
    const uploadedFile: UploadedFile = {
      id: fileId,
      name: file.name,
      size: file.size,
      status: "uploading",
      progress: 0,
    };
    
    setFiles(prev => [...prev, uploadedFile]);

    try {
      const formData = new FormData();
      formData.append("file", file);

      const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
      const response = await fetch(`${apiUrl}/api/v1/upload/file`, {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        throw new Error(`Upload failed: ${response.statusText}`);
      }

      const result = await response.json();

      // Update file status
      setFiles(prev =>
        prev.map(f =>
          f.id === fileId
            ? { ...f, status: "success", progress: 100, message: result.message }
            : f
        )
      );

      toast({
        title: "Upload Successful",
        description: `${file.name} will be processed by Airflow within 5 minutes.`,
      });
    } catch (error) {
      // Update file status to error
      setFiles(prev =>
        prev.map(f =>
          f.id === fileId
            ? {
                ...f,
                status: "error",
                progress: 0,
                message: error instanceof Error ? error.message : "Upload failed",
              }
            : f
        )
      );

      toast({
        title: "Upload Failed",
        description: error instanceof Error ? error.message : "Failed to upload file",
        variant: "destructive",
      });
    }
  };

  const handleDrop = useCallback(
    async (e: React.DragEvent) => {
      e.preventDefault();
      setIsDragging(false);

      const droppedFiles = Array.from(e.dataTransfer.files);
      const pdfFiles = droppedFiles.filter(file => file.type === "application/pdf");

      if (pdfFiles.length === 0) {
        toast({
          title: "Invalid Files",
          description: "Please upload PDF files only",
          variant: "destructive",
        });
        return;
      }

      if (pdfFiles.length > 10) {
        toast({
          title: "Too Many Files",
          description: "Maximum 10 files can be uploaded at once",
          variant: "destructive",
        });
        return;
      }

      // Upload all files
      for (const file of pdfFiles) {
        await uploadFile(file);
      }
    },
    [toast]
  );

  const handleFileSelect = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFiles = e.target.files;
    if (!selectedFiles) return;

    const pdfFiles = Array.from(selectedFiles).filter(
      file => file.type === "application/pdf"
    );

    if (pdfFiles.length === 0) {
      toast({
        title: "Invalid Files",
        description: "Please upload PDF files only",
        variant: "destructive",
      });
      return;
    }

    // Upload all files
    for (const file of pdfFiles) {
      await uploadFile(file);
    }

    // Reset input
    e.target.value = "";
  };

  const formatFileSize = (bytes: number): string => {
    if (bytes === 0) return "0 Bytes";
    const k = 1024;
    const sizes = ["Bytes", "KB", "MB", "GB"];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + " " + sizes[i];
  };

  const getStatusIcon = (status: UploadedFile["status"]) => {
    switch (status) {
      case "uploading":
        return <Loader2 className="h-4 w-4 animate-spin text-blue-500" />;
      case "success":
        return <CheckCircle className="h-4 w-4 text-green-500" />;
      case "error":
        return <XCircle className="h-4 w-4 text-red-500" />;
      default:
        return <File className="h-4 w-4 text-gray-500" />;
    }
  };

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Upload className="h-5 w-5" />
            Upload Documents
          </CardTitle>
          <CardDescription>
            Upload PDF files to add them to your RAG knowledge base. Files will be
            automatically processed by Apache Airflow.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div
            className={`border-2 border-dashed rounded-lg p-8 text-center transition-colors ${
              isDragging
                ? "border-primary bg-primary/5"
                : "border-muted-foreground/25 hover:border-primary/50"
            }`}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
          >
            <Upload className="h-12 w-12 mx-auto mb-4 text-muted-foreground" />
            <h3 className="text-lg font-semibold mb-2">
              Drop PDF files here or click to browse
            </h3>
            <p className="text-sm text-muted-foreground mb-4">
              Supports PDF files up to 50MB. Maximum 10 files at once.
            </p>
            <input
              type="file"
              id="file-upload"
              className="hidden"
              accept=".pdf"
              multiple
              onChange={handleFileSelect}
            />
            <Button asChild>
              <label htmlFor="file-upload" className="cursor-pointer">
                Select Files
              </label>
            </Button>
          </div>

          {/* Processing Info */}
          <div className="mt-6 p-4 bg-blue-50 dark:bg-blue-950/20 rounded-lg border border-blue-200 dark:border-blue-800">
            <div className="flex items-start gap-3">
              <AlertCircle className="h-5 w-5 text-blue-600 dark:text-blue-400 mt-0.5" />
              <div className="text-sm">
                <p className="font-medium text-blue-900 dark:text-blue-100 mb-1">
                  Automated Processing Pipeline
                </p>
                <p className="text-blue-700 dark:text-blue-300">
                  Uploaded files are automatically processed by Apache Airflow every 5 minutes:
                </p>
                <ol className="list-decimal list-inside mt-2 space-y-1 text-blue-600 dark:text-blue-400">
                  <li>Text extraction from PDF</li>
                  <li>Chunking into semantic segments</li>
                  <li>Embedding generation</li>
                  <li>Storage in vector database</li>
                </ol>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Upload History */}
      {files.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Upload History</CardTitle>
            <CardDescription>
              Track the status of your uploaded files
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {files.map(file => (
                <div
                  key={file.id}
                  className="flex items-center gap-4 p-4 rounded-lg border bg-card"
                >
                  {getStatusIcon(file.status)}
                  <div className="flex-1 min-w-0">
                    <p className="font-medium truncate">{file.name}</p>
                    <p className="text-sm text-muted-foreground">
                      {formatFileSize(file.size)}
                    </p>
                    {file.message && (
                      <p className="text-xs text-muted-foreground mt-1">
                        {file.message}
                      </p>
                    )}
                    {file.status === "uploading" && (
                      <Progress value={file.progress} className="mt-2 h-1" />
                    )}
                  </div>
                  <div className="text-sm font-medium">
                    {file.status === "success" && (
                      <span className="text-green-600">Uploaded</span>
                    )}
                    {file.status === "error" && (
                      <span className="text-red-600">Failed</span>
                    )}
                    {file.status === "uploading" && (
                      <span className="text-blue-600">Uploading...</span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
