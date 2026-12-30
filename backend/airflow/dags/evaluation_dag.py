"""
Airflow DAG for RAG evaluation pipeline.

This DAG handles:
1. Collecting test queries and ground truth
2. Running queries through the RAG system
3. Evaluating responses with RAGAS metrics
4. Storing evaluation results
"""

from datetime import datetime, timedelta
from typing import Any, Dict, List

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.utils.dates import days_ago

# Default arguments for the DAG
default_args = {
    "owner": "rag-portfolio",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
}


def load_test_queries(**context) -> List[Dict[str, Any]]:
    """
    Load test queries and ground truth answers.
    
    Returns:
        List of test query data
    """
    # TODO: Load from a test file or database
    # For now, use sample queries
    test_queries = [
        {
            "query": "What are the main technical skills?",
            "ground_truth": None,  # Optional ground truth
        },
        {
            "query": "What is the professional experience?",
            "ground_truth": None,
        },
        {
            "query": "What education background is there?",
            "ground_truth": None,
        },
        {
            "query": "What projects have been completed?",
            "ground_truth": None,
        },
        {
            "query": "What certifications are held?",
            "ground_truth": None,
        },
    ]
    
    print(f"Loaded {len(test_queries)} test queries")
    context["ti"].xcom_push(key="test_queries", value=test_queries)
    
    return test_queries


def run_rag_queries(**context) -> List[Dict[str, Any]]:
    """
    Run test queries through the RAG system.
    
    Returns:
        List of query results with responses and contexts
    """
    import asyncio
    import sys
    sys.path.insert(0, "/app")
    
    from app.services.embedding_service import EmbeddingService
    from app.services.rag_service import RAGService
    
    ti = context["ti"]
    test_queries = ti.xcom_pull(key="test_queries", task_ids="load_queries")
    
    if not test_queries:
        print("No test queries to run")
        return []
    
    # Initialize services
    embedding_service = EmbeddingService()
    rag_service = RAGService(embedding_service=embedding_service)
    
    results = []
    
    async def process_query(query_data):
        try:
            response = await rag_service.query(
                question=query_data["query"],
                top_k=5,
                include_sources=True,
            )
            
            return {
                "query": query_data["query"],
                "ground_truth": query_data.get("ground_truth"),
                "response": response.message,
                "contexts": [s.content for s in response.sources],
                "metrics": response.metrics,
            }
        except Exception as e:
            print(f"Error processing query: {e}")
            return None
    
    # Run queries
    loop = asyncio.get_event_loop()
    
    for query_data in test_queries:
        result = loop.run_until_complete(process_query(query_data))
        if result:
            results.append(result)
            print(f"Processed query: {query_data['query'][:50]}...")
    
    ti.xcom_push(key="query_results", value=results)
    return results


def evaluate_responses(**context) -> List[Dict[str, Any]]:
    """
    Evaluate responses using RAGAS metrics.
    
    Returns:
        List of evaluation results
    """
    import asyncio
    import sys
    sys.path.insert(0, "/app")
    
    from app.services.evaluation_service import EvaluationService
    
    ti = context["ti"]
    query_results = ti.xcom_pull(key="query_results", task_ids="run_queries")
    
    if not query_results:
        print("No results to evaluate")
        return []
    
    evaluation_service = EvaluationService()
    evaluations = []
    
    async def evaluate_single(result):
        try:
            eval_result = await evaluation_service.evaluate_response(
                query=result["query"],
                response=result["response"],
                contexts=result["contexts"],
                ground_truth=result.get("ground_truth"),
            )
            
            if eval_result.status == "unavailable":
                print(f"Evaluation unavailable: {eval_result.error}")
                return None
            
            return {
                "query": result["query"],
                "response": result["response"],
                "evaluation_id": str(eval_result.id),
                "metrics": {
                    "faithfulness": eval_result.metrics.faithfulness,
                    "answer_relevancy": eval_result.metrics.answer_relevancy,
                    "context_precision": eval_result.metrics.context_precision,
                    "context_recall": eval_result.metrics.context_recall,
                },
            }
        except Exception as e:
            print(f"Error evaluating: {e}")
            return None
    
    loop = asyncio.get_event_loop()
    
    for result in query_results:
        eval_data = loop.run_until_complete(evaluate_single(result))
        if eval_data:
            evaluations.append(eval_data)
            print(f"Evaluated query: {result['query'][:50]}...")
    
    ti.xcom_push(key="evaluations", value=evaluations)
    return evaluations


def store_evaluation_results(**context) -> Dict[str, Any]:
    """
    Store evaluation results in the database.
    
    Returns:
        Summary statistics
    """
    import sys
    sys.path.insert(0, "/app")
    
    from uuid import UUID
    
    from sqlalchemy.orm import Session
    
    from app.db.session import SessionLocal
    from app.db import models
    
    ti = context["ti"]
    evaluations = ti.xcom_pull(key="evaluations", task_ids="evaluate_responses")
    
    if not evaluations:
        print("No evaluations to store")
        return {"total": 0}
    
    db = SessionLocal()
    
    try:
        for eval_data in evaluations:
            # Store in database
            db_eval = models.EvaluationResult(
                query=eval_data["query"],
                response=eval_data["response"],
                faithfulness=eval_data["metrics"].get("faithfulness"),
                answer_relevancy=eval_data["metrics"].get("answer_relevancy"),
                context_precision=eval_data["metrics"].get("context_precision"),
                context_recall=eval_data["metrics"].get("context_recall"),
            )
            db.add(db_eval)
        
        db.commit()
        
    finally:
        db.close()
    
    # Calculate summary
    metrics = [e["metrics"] for e in evaluations]
    
    def avg(values):
        valid = [v for v in values if v is not None]
        return sum(valid) / len(valid) if valid else None
    
    summary = {
        "total_evaluations": len(evaluations),
        "avg_faithfulness": avg([m.get("faithfulness") for m in metrics]),
        "avg_answer_relevancy": avg([m.get("answer_relevancy") for m in metrics]),
        "avg_context_precision": avg([m.get("context_precision") for m in metrics]),
        "avg_context_recall": avg([m.get("context_recall") for m in metrics]),
    }
    
    print(f"Stored {summary['total_evaluations']} evaluation results")
    print(f"Average scores: {summary}")
    
    return summary


# Create the DAG
with DAG(
    dag_id="rag_evaluation",
    default_args=default_args,
    description="Evaluate RAG system performance using RAGAS metrics",
    schedule_interval="0 6 * * 0",  # Run weekly on Sunday at 6 AM
    start_date=days_ago(1),
    catchup=False,
    tags=["rag", "evaluation", "ragas"],
) as dag:
    
    # Task 1: Load test queries
    load_task = PythonOperator(
        task_id="load_queries",
        python_callable=load_test_queries,
        provide_context=True,
    )
    
    # Task 2: Run RAG queries
    query_task = PythonOperator(
        task_id="run_queries",
        python_callable=run_rag_queries,
        provide_context=True,
    )
    
    # Task 3: Evaluate responses
    eval_task = PythonOperator(
        task_id="evaluate_responses",
        python_callable=evaluate_responses,
        provide_context=True,
    )
    
    # Task 4: Store results
    store_task = PythonOperator(
        task_id="store_results",
        python_callable=store_evaluation_results,
        provide_context=True,
    )
    
    # Define task dependencies
    load_task >> query_task >> eval_task >> store_task
