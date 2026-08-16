import os
import faiss
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer
from pathlib import Path
from typing import List, Dict, Any, Optional
from src import config

# Singleton embedding model
_embed_model = None

def get_embedding_model():
    global _embed_model
    if _embed_model is None:
        model_name = config.EMBEDDINGS_MODEL
        print(f"Loading SentenceTransformer model: {model_name}...")
        # SentenceTransformer automatically uses CUDA if available
        _embed_model = SentenceTransformer(model_name)
    return _embed_model

class VectorStore:
    def __init__(self):
        self.embed_model = get_embedding_model()
        self.index: Optional[faiss.IndexFlatIP] = None
        self.metadata_df: pd.DataFrame = pd.DataFrame()

    def add_documents(self, df_chunks: pd.DataFrame):
        """
        Generates embeddings for the text chunks in the DataFrame,
        and adds them to a new FAISS Inner Product index (for cosine similarity).
        """
        if df_chunks.empty or "text" not in df_chunks.columns:
            print("⚠️ Cannot build index: input DataFrame is empty or lacks 'text' column.")
            return

        print(f"🧠 Generating embeddings for {len(df_chunks)} chunks...")
        texts = df_chunks["text"].astype(str).tolist()
        
        # SentenceTransformer encodes, we normalize for inner product (cosine similarity)
        embeddings = self.embed_model.encode(
            texts,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=True
        ).astype('float32')

        # Inner Product Index
        dimension = embeddings.shape[1]
        self.index = faiss.IndexFlatIP(dimension)
        self.index.add(embeddings)
        
        # Save a copy of the metadata DataFrame
        self.metadata_df = df_chunks.copy().reset_index(drop=True)
        print(f"✅ FAISS index built with {self.index.ntotal} chunks.")

    def save(self, output_dir: Path, name: str = "vector_store"):
        """
        Saves the FAISS index binary and metadata CSV file to disk.
        """
        if self.index is None or self.metadata_df.empty:
            print("⚠️ Nothing to save: index is empty.")
            return

        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)

        index_file = out_path / f"{name}.faiss"
        metadata_file = out_path / f"{name}_metadata.csv"

        # Save index
        faiss.write_index(self.index, str(index_file))
        # Save metadata
        self.metadata_df.to_csv(metadata_file, index=False)
        print(f"💾 Vector store saved successfully to {out_path}")

    def load(self, input_dir: Path, name: str = "vector_store") -> bool:
        """
        Loads the FAISS index binary and metadata CSV from disk.
        """
        in_path = Path(input_dir)
        index_file = in_path / f"{name}.faiss"
        metadata_file = in_path / f"{name}_metadata.csv"

        if not index_file.exists() or not metadata_file.exists():
            print(f"⚠️ Index files not found under {in_path}")
            return False

        try:
            self.index = faiss.read_index(str(index_file))
            self.metadata_df = pd.read_csv(metadata_file)
            print(f"📂 Loaded vector store with {self.index.ntotal} entries.")
            return True
        except Exception as e:
            print(f"Error loading vector store: {e}")
            return False

    def search(self, query: str, k: int = 15) -> List[Dict[str, Any]]:
        """
        Queries the FAISS index and returns a list of dictionaries 
        containing matching chunks and metadata.
        """
        if self.index is None or self.metadata_df.empty:
            print("⚠️ Search bypassed: FAISS index is empty.")
            return []

        # Encode query and normalize
        query_vector = self.embed_model.encode(
            [query], 
            convert_to_numpy=True, 
            normalize_embeddings=True
        ).astype('float32')

        # Perform FAISS search
        distances, indices = self.index.search(query_vector, k)
        
        results = []
        for rank, (idx, score) in enumerate(zip(indices[0], distances[0])):
            if idx != -1 and idx < len(self.metadata_df):
                row = self.metadata_df.iloc[idx].to_dict()
                row["similarity_score"] = float(score)
                row["search_rank"] = rank + 1
                results.append(row)
                
        return results
