"use client";

import { FileUpload } from "@/components/upload/FileUpload";

export default function UploadPage() {
  return (
    <div className="container mx-auto py-8 px-4">
      <div className="max-w-4xl mx-auto">
        <div className="mb-8">
          <h1 className="text-3xl font-bold mb-2">Document Upload</h1>
          <p className="text-muted-foreground">
            Upload PDF documents to enhance your RAG knowledge base. All files are
            automatically processed through Apache Airflow pipelines.
          </p>
        </div>
        
        <FileUpload />
      </div>
    </div>
  );
}
