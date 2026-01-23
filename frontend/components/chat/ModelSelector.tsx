"use client";

import { useState, useEffect } from "react";
import { Brain, Settings, Check } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import { useToast } from "@/hooks/use-toast";

// Available OpenRouter models
const MODELS = [
  {
    id: "meta-llama/llama-3-8b-instruct",
    name: "Llama 3 8B Instruct",
    description: "Meta's Llama 3, great for general chat",
    provider: "Meta",
    free: true,
  },
  {
    id: "meta-llama/llama-3.1-8b-instruct",
    name: "Llama 3.1 8B Instruct",
    description: "Improved version of Llama 3",
    provider: "Meta",
    free: true,
  },
  {
    id: "microsoft/wizardlm-2-8x22b",
    name: "WizardLM-2 8x22B",
    description: "Microsoft's powerful instruction-following model",
    provider: "Microsoft",
    free: true,
  },
  {
    id: "google/gemma-2-9b-it",
    name: "Gemma 2 9B IT",
    description: "Google's lightweight but capable model",
    provider: "Google",
    free: true,
  },
  {
    id: "anthropic/claude-3-haiku",
    name: "Claude 3 Haiku",
    description: "Anthropic's fast and efficient model",
    provider: "Anthropic",
    free: false,
  },
];

interface ModelSelectorProps {
  selectedModel?: string;
  onModelChange?: (model: string) => void;
  showLabel?: boolean;
}

export function ModelSelector({ 
  selectedModel = "meta-llama/llama-3-8b-instruct",
  onModelChange,
  showLabel = true 
}: ModelSelectorProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [currentModel, setCurrentModel] = useState(selectedModel);
  const { toast } = useToast();

  useEffect(() => {
    setCurrentModel(selectedModel);
  }, [selectedModel]);

  const handleModelChange = (modelId: string) => {
    setCurrentModel(modelId);
    onModelChange?.(modelId);
    setIsOpen(false);
    
    const model = MODELS.find(m => m.id === modelId);
    toast({
      title: "Model Changed",
      description: `Switched to ${model?.name}`,
    });
  };

  const currentModelData = MODELS.find(m => m.id === currentModel);

  return (
    <div className="relative">
      {showLabel && (
        <Label className="text-sm font-medium mb-2 block">
          AI Model
        </Label>
      )}
      
      <Button
        variant="outline"
        onClick={() => setIsOpen(!isOpen)}
        className="w-full justify-between"
      >
        <div className="flex items-center gap-2">
          <Brain className="h-4 w-4" />
          <span className="truncate">
            {currentModelData?.name || "Select Model"}
          </span>
        </div>
        <Settings className="h-4 w-4" />
      </Button>

      {isOpen && (
        <Card className="absolute top-full mt-2 w-80 z-50 shadow-lg">
          <CardHeader className="pb-3">
            <CardTitle className="text-sm flex items-center gap-2">
              <Brain className="h-4 w-4" />
              Choose AI Model
            </CardTitle>
          </CardHeader>
          <CardContent className="pt-0">
            <RadioGroup value={currentModel} onValueChange={handleModelChange}>
              {MODELS.map((model) => (
                <div key={model.id} className="space-y-2">
                  <div className="flex items-start space-x-2">
                    <RadioGroupItem value={model.id} id={model.id} className="mt-1" />
                    <div className="flex-1 space-y-1">
                      <Label 
                        htmlFor={model.id} 
                        className="text-sm font-medium cursor-pointer flex items-center gap-2"
                      >
                        {model.name}
                        {model.free && (
                          <span className="text-xs bg-green-100 text-green-800 px-2 py-0.5 rounded">
                            FREE
                          </span>
                        )}
                        {currentModel === model.id && (
                          <Check className="h-3 w-3 text-green-600" />
                        )}
                      </Label>
                      <p className="text-xs text-muted-foreground">
                        {model.description}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        Provider: {model.provider}
                      </p>
                    </div>
                  </div>
                </div>
              ))}
            </RadioGroup>
            
            <div className="mt-4 pt-3 border-t">
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setIsOpen(false)}
                className="w-full"
              >
                Close
              </Button>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
