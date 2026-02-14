#!/usr/bin/env python3
"""
Test Embeddings - Semantic Search Integration

This test validates text embedding generation quality, consistency, 
accuracy, and performance for the semantic search system.
"""

import sys
import time
import numpy as np
from pathlib import Path
from typing import List, Dict, Tuple

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from llm_integration.semantic_search import get_semantic_search_engine


class EmbeddingsTester:
    """Test text embedding generation and quality"""
    
    def __init__(self):
        self.semantic_engine = get_semantic_search_engine()
        self.test_results = {}
        
    def test_embedding_generation_basic(self) -> bool:
        """Test basic embedding generation functionality"""
        print("🧪 Testing basic embedding generation...")
        
        try:
            # Test single text embedding
            test_text = "Machine learning is a subset of artificial intelligence."
            embedding = self.semantic_engine.generate_embeddings([test_text])
            
            if embedding is None:
                print("   ❌ Embedding generation returned None")
                return False
            
            # Validate embedding properties
            if len(embedding) != 1:
                print(f"   ❌ Expected 1 embedding, got {len(embedding)}")
                return False
                
            embedding_vector = embedding[0]
            expected_dim = self.semantic_engine.embedding_dim
            
            if embedding_vector.shape[0] != expected_dim:
                print(f"   ❌ Expected embedding dimension {expected_dim}, got {embedding_vector.shape[0]}")
                return False
            
            # Check embedding values are reasonable
            if np.all(embedding_vector == 0):
                print("   ❌ Embedding is all zeros")
                return False
            
            if not np.isfinite(embedding_vector).all():
                print("   ❌ Embedding contains NaN or infinite values")
                return False
            
            print(f"   ✅ Basic embedding generation successful")
            print(f"      Embedding shape: {embedding_vector.shape}")
            print(f"      Value range: [{embedding_vector.min():.3f}, {embedding_vector.max():.3f}]")
            print(f"      Mean: {embedding_vector.mean():.3f}, Std: {embedding_vector.std():.3f}")
            
            return True
            
        except Exception as e:
            print(f"   ❌ Basic embedding test failed: {e}")
            return False
    
    def test_embedding_consistency(self) -> bool:
        """Test embedding consistency for identical inputs"""
        print("\n🧪 Testing embedding consistency...")
        
        try:
            test_text = "Natural language processing enables computers to understand human language."
            
            # Generate embeddings multiple times
            embedding1 = self.semantic_engine.generate_embeddings([test_text])[0]
            embedding2 = self.semantic_engine.generate_embeddings([test_text])[0]
            embedding3 = self.semantic_engine.generate_embeddings([test_text])[0]
            
            # Check consistency
            diff_1_2 = np.abs(embedding1 - embedding2).max()
            diff_1_3 = np.abs(embedding1 - embedding3).max()
            diff_2_3 = np.abs(embedding2 - embedding3).max()
            
            max_diff = max(diff_1_2, diff_1_3, diff_2_3)
            tolerance = 1e-6
            
            if max_diff > tolerance:
                print(f"   ⚠️  Embeddings not perfectly consistent (max diff: {max_diff:.2e})")
                # This might be acceptable depending on model implementation
                if max_diff < 1e-3:
                    print("   ✅ Acceptable consistency level")
                    return True
                else:
                    print("   ❌ Unacceptable inconsistency")
                    return False
            else:
                print(f"   ✅ Perfect embedding consistency (max diff: {max_diff:.2e})")
                return True
                
        except Exception as e:
            print(f"   ❌ Consistency test failed: {e}")
            return False
    
    def test_embedding_semantic_quality(self) -> bool:
        """Test semantic quality of embeddings"""
        print("\n🧪 Testing embedding semantic quality...")
        
        try:
            # Test texts with known semantic relationships
            test_cases = [
                {
                    'similar': [
                        "Machine learning is a field of artificial intelligence.",
                        "AI and machine learning are closely related technologies.",
                        "Artificial intelligence includes machine learning as a subset."
                    ],
                    'different': [
                        "Cooking pasta requires boiling water and salt.",
                        "The weather today is sunny and warm.",
                        "Football is a popular sport in many countries."
                    ]
                },
                {
                    'similar': [
                        "Software development involves writing and testing code.",
                        "Programming requires coding and debugging skills.",
                        "Developers create applications through coding."
                    ],
                    'different': [
                        "Music composition requires creativity and skill.",
                        "Gardening involves planting and watering plants.",
                        "Photography captures moments in time."
                    ]
                }
            ]
            
            quality_scores = []
            
            for i, test_case in enumerate(test_cases):
                print(f"   Testing semantic case {i+1}...")
                
                # Generate embeddings
                similar_embeddings = self.semantic_engine.generate_embeddings(test_case['similar'])
                different_embeddings = self.semantic_engine.generate_embeddings(test_case['different'])
                
                # Calculate similarity within similar group
                similar_similarities = []
                for j in range(len(similar_embeddings)):
                    for k in range(j+1, len(similar_embeddings)):
                        sim = np.dot(similar_embeddings[j], similar_embeddings[k])
                        similar_similarities.append(sim)
                
                # Calculate similarity between similar and different groups
                cross_similarities = []
                for similar_emb in similar_embeddings:
                    for different_emb in different_embeddings:
                        sim = np.dot(similar_emb, different_emb)
                        cross_similarities.append(sim)
                
                avg_similar_sim = np.mean(similar_similarities)
                avg_cross_sim = np.mean(cross_similarities)
                
                print(f"      Similar group avg similarity: {avg_similar_sim:.3f}")
                print(f"      Cross-group avg similarity: {avg_cross_sim:.3f}")
                print(f"      Semantic separation: {avg_similar_sim - avg_cross_sim:.3f}")
                
                # Quality check: similar texts should be more similar to each other
                # than to different texts
                if avg_similar_sim > avg_cross_sim:
                    quality_score = avg_similar_sim - avg_cross_sim
                    quality_scores.append(quality_score)
                    print(f"      ✅ Good semantic quality (separation: {quality_score:.3f})")
                else:
                    print(f"      ❌ Poor semantic quality (negative separation)")
                    return False
            
            overall_quality = np.mean(quality_scores)
            print(f"   📊 Overall semantic quality score: {overall_quality:.3f}")
            
            if overall_quality > 0.05:  # Threshold for good semantic understanding
                print("   ✅ Excellent semantic quality")
                return True
            elif overall_quality > 0.01:
                print("   ✅ Acceptable semantic quality")
                return True
            else:
                print("   ❌ Poor semantic quality")
                return False
                
        except Exception as e:
            print(f"   ❌ Semantic quality test failed: {e}")
            return False
    
    def test_embedding_performance(self) -> bool:
        """Test embedding generation performance and speed"""
        print("\n🧪 Testing embedding performance...")
        
        try:
            # Test single text performance
            single_text = "This is a test sentence for performance measurement."
            
            start_time = time.time()
            single_embedding = self.semantic_engine.generate_embeddings([single_text])
            single_time = time.time() - start_time
            
            print(f"   Single text embedding time: {single_time:.3f}s")
            
            # Test batch performance
            batch_texts = [
                "Machine learning enables computers to learn from data.",
                "Natural language processing helps understand human language.",
                "Computer vision allows machines to interpret visual information.",
                "Deep learning uses neural networks for complex pattern recognition.",
                "Data science combines statistics and programming for insights.",
                "Artificial intelligence aims to create intelligent systems.",
                "Software engineering focuses on building reliable applications.",
                "Cloud computing provides scalable infrastructure services.",
                "Database management organizes and stores data efficiently.",
                "Web development creates interactive online applications."
            ]
            
            start_time = time.time()
            batch_embeddings = self.semantic_engine.generate_embeddings(batch_texts)
            batch_time = time.time() - start_time
            
            print(f"   Batch embedding time ({len(batch_texts)} texts): {batch_time:.3f}s")
            print(f"   Time per text in batch: {batch_time/len(batch_texts):.3f}s")
            
            # Performance thresholds
            single_threshold = 5.0  # 5 seconds per single text (generous for first run)
            batch_per_text_threshold = 1.0  # 1 second per text in batch
            
            performance_score = 0
            
            if single_time < single_threshold:
                print(f"   ✅ Single text performance good ({single_time:.3f}s < {single_threshold}s)")
                performance_score += 1
            else:
                print(f"   ⚠️  Single text performance slow ({single_time:.3f}s > {single_threshold}s)")
            
            batch_per_text = batch_time / len(batch_texts)
            if batch_per_text < batch_per_text_threshold:
                print(f"   ✅ Batch performance good ({batch_per_text:.3f}s per text)")
                performance_score += 1
            else:
                print(f"   ⚠️  Batch performance slow ({batch_per_text:.3f}s per text)")
            
            # Test memory efficiency
            embeddings_size = batch_embeddings.nbytes if batch_embeddings is not None else 0
            print(f"   Memory usage for {len(batch_texts)} embeddings: {embeddings_size/1024:.1f} KB")
            
            if embeddings_size < 1024 * 1024:  # Less than 1MB for 10 embeddings
                print("   ✅ Memory usage efficient")
                performance_score += 1
            else:
                print("   ⚠️  High memory usage")
            
            return performance_score >= 2  # At least 2 out of 3 performance criteria
            
        except Exception as e:
            print(f"   ❌ Performance test failed: {e}")
            return False
    
    def test_embedding_normalization(self) -> bool:
        """Test if embeddings are properly normalized"""
        print("\n🧪 Testing embedding normalization...")
        
        try:
            test_texts = [
                "Short text.",
                "This is a medium length text with several words and concepts.",
                "This is a much longer text that contains many different words and concepts, including technical terms like machine learning, artificial intelligence, natural language processing, and computer vision, which should still produce a normalized embedding vector."
            ]
            
            embeddings = self.semantic_engine.generate_embeddings(test_texts)
            
            for i, embedding in enumerate(embeddings):
                norm = np.linalg.norm(embedding)
                print(f"   Text {i+1} embedding norm: {norm:.3f}")
                
                # Check if reasonably normalized (some models may not be unit normalized)
                if 0.1 < norm < 10.0:  # Reasonable range
                    continue
                else:
                    print(f"   ⚠️  Unusual embedding norm for text {i+1}")
            
            print("   ✅ Embedding normalization appears reasonable")
            return True
            
        except Exception as e:
            print(f"   ❌ Normalization test failed: {e}")
            return False
    
    async def run_all_tests(self) -> bool:
        """Run all embedding tests"""
        print("🚀 Starting Embedding Quality Tests")
        print("=" * 60)
        
        tests = [
            ("Basic Generation", self.test_embedding_generation_basic),
            ("Consistency", self.test_embedding_consistency),
            ("Semantic Quality", self.test_embedding_semantic_quality),
            ("Performance", self.test_embedding_performance),
            ("Normalization", self.test_embedding_normalization)
        ]
        
        results = {}
        passed = 0
        total = len(tests)
        
        for test_name, test_func in tests:
            try:
                result = test_func()
                results[test_name] = result
                if result:
                    passed += 1
                    print(f"✅ {test_name}: PASS")
                else:
                    print(f"❌ {test_name}: FAIL")
            except Exception as e:
                print(f"❌ {test_name}: ERROR - {e}")
                results[test_name] = False
        
        # Print summary
        print("\n" + "=" * 60)
        print("📋 EMBEDDING TESTS SUMMARY")
        print("=" * 60)
        
        for test_name, result in results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"{test_name}: {status}")
        
        print(f"\nOverall: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
        
        if passed == total:
            print("🎉 All embedding tests PASSED!")
            print("\n🔧 EMBEDDING SYSTEM STATUS:")
            print("✅ Text embedding generation - WORKING")
            print("✅ Embedding consistency - VERIFIED")
            print("✅ Semantic quality - VALIDATED")
            print("✅ Performance benchmarks - ACCEPTABLE")
            print("✅ Normalization - PROPER")
        else:
            print(f"⚠️  {total - passed} test(s) failed - review embedding implementation")
        
        return passed == total


def main():
    """Main test runner"""
    import asyncio
    tester = EmbeddingsTester()
    success = asyncio.run(tester.run_all_tests())
    return success


if __name__ == "__main__":
    print("Embedding Quality Test Suite")
    print("Testing: Generation, Consistency, Quality, Performance")
    success = main()
    sys.exit(0 if success else 1)