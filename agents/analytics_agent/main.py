import time
import schedule
import os
import logging
from sqlalchemy import create_engine, text
import redis
import json

# Configure Logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("analytics_agent")

# Configuration
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://promptvoice:password@postgres:5432/promptvoice")
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")
AGENT_NAME = os.getenv("AGENT_NAME", "analytics_agent")

# Connections
engine = create_engine(DATABASE_URL)
redis_client = redis.from_url(REDIS_URL, decode_responses=True)

def log_agent_action(action_type, action_data, outcome="success"):
    """Log agent action to database"""
    try:
        with engine.connect() as conn:
            query = text("""
                INSERT INTO agent_actions (agent_name, action_type, action_data, outcome)
                VALUES (:agent_name, :action_type, :action_data, :outcome)
            """)
            conn.execute(query, {
                "agent_name": AGENT_NAME,
                "action_type": action_type,
                "action_data": json.dumps(action_data),
                "outcome": outcome
            })
            conn.commit()
    except Exception as e:
        logger.error(f"Failed to log action: {e}")

def check_system_health():
    """Monitor system health metrics"""
    logger.info("Running health check...")
    
    health_score = 100
    issues = []
    
    # 1. Check Database Latency
    try:
        start = time.time()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        db_latency = (time.time() - start) * 1000
        if db_latency > 100:
            health_score -= 10
            issues.append(f"High DB latency: {db_latency:.2f}ms")
    except Exception as e:
        health_score -= 50
        issues.append(f"DB Connection failed: {str(e)}")

    # 2. Check Redis Latency
    try:
        start = time.time()
        redis_client.ping()
        redis_latency = (time.time() - start) * 1000
        if redis_latency > 50:
            health_score -= 5
            issues.append(f"High Redis latency: {redis_latency:.2f}ms")
    except Exception as e:
        health_score -= 30
        issues.append(f"Redis Connection failed: {str(e)}")

    # Update Product State
    try:
        with engine.connect() as conn:
            conn.execute(text("""
                UPDATE product_state 
                SET product_health_score = :score, 
                    updated_at = NOW()
                WHERE current_phase = 'MVP'
            """), {"score": health_score})
            conn.commit()
            
        log_agent_action("health_check", {
            "score": health_score,
            "issues": issues
        })
        
        logger.info(f"Health check complete. Score: {health_score}")
        
    except Exception as e:
        logger.error(f"Failed to update product state: {e}")

def main():
    logger.info(f"Starting {AGENT_NAME}...")
    
    # Initial check
    check_system_health()
    
    # Schedule periodic checks
    schedule.every(1).minutes.do(check_system_health)
    
    while True:
        schedule.run_pending()
        time.sleep(1)

if __name__ == "__main__":
    main()
