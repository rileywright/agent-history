# Cloud Database Setup for Agentic AI Context History

## 🚀 Recommended: Supabase (Free & Easy)

### Why Supabase?
- ✅ **Free tier** with 500MB database (perfect for testing)
- ✅ **pgvector extension** pre-installed
- ✅ **Connection strings** ready to copy-paste
- ✅ **No Docker required**
- ✅ **Browser-based management**
- ✅ **Auto-scaling** when needed

### Quick Setup (5 minutes)

#### 1. Create Supabase Account
1. Go to https://supabase.com
2. Click "Start your project" 
3. Sign up with GitHub/Google

#### 2. Create New Project
1. Click "New Project"
2. Choose organization
3. Project name: `agentic-history`
4. Database password: Generate strong password
5. Region: Choose closest to you
6. Click "Create new project"

#### 3. Get Connection String
1. Go to Project Settings → Database
2. Find "Connection string"
3. Copy the **URI** (looks like: `postgresql://postgres:[YOUR-PASSWORD]@db.[PROJECT-REF].supabase.co:5432/postgres`)

#### 4. Enable pgvector
1. Go to Database → Extensions
2. Search for "vector"
3. Click "Enable" on pgvector

#### 5. Run Schema
1. Go to Database → SQL Editor
2. Copy-paste the schema from `migrations/001_initial_schema_fixed.sql`
3. Click "Run"

### Environment Setup
```bash
# Set your cloud database URL
export AI_MEMORY_DB_URL="postgresql://postgres:[YOUR-PASSWORD]@db.[PROJECT-REF].supabase.co:5432/postgres"

# Test connection
python -c "from agentic_history import Memory; memory = Memory(); print('Connected to cloud database!')"
```

## 🌟 Alternative: Neon (Also Free)

### Setup Neon
1. Go to https://neon.tech
2. Sign up and create project
3. Copy connection string
4. Enable pgvector in console
5. Run schema

## 🎯 Production Options

### AWS RDS
- **More robust** for production
- **Higher performance**
- **Paid** ($25+/month)
- **More complex setup**

### Google Cloud SQL
- **Similar to RDS**
- **Good integration** with Google services
- **Paid** option

## 📋 Configuration Examples

### Development (Cloud)
```python
from agentic_history import Memory

# Auto-uses environment variable
memory = Memory()

# Or specify directly
memory = Memory(
    database_url="postgresql://user:pass@cloud-db.supabase.co:5432/postgres"
)
```

### Production (Cloud)
```python
from agentic_history import SecureMemory

# Enterprise cloud setup
secure_memory = SecureMemory(
    database_url="postgresql://user:pass@prod-db.supabase.co:5432/postgres",
    agent_id="production_agent",
    api_key="secure_api_key"
)
```

## 🔧 Migration from Local to Cloud

### If you have local data:
```python
# Export from local
local_memory = Memory(database_url="postgresql://localhost:5432/ai_memory")
sessions = local_memory.get_all_sessions()

# Import to cloud
cloud_memory = Memory(database_url="postgresql://cloud-db.supabase.co:5432/postgres")
for session in sessions:
    cloud_memory.create_session(session.title, session.metadata)
```

## 🎉 Benefits

### For Users:
- ✅ **Zero setup** - just copy connection string
- ✅ **No Docker** required
- ✅ **Instant** database access
- ✅ **Auto-backups** handled by provider
- ✅ **Scalable** when needed

### For Developers:
- ✅ **Simpler onboarding**
- ✅ **Better testing** environment
- ✅ **Production-ready** from day one
- ✅ **Focus on features**, not infrastructure

## 📝 Next Steps

1. **Choose provider** (Supabase recommended)
2. **Create project** (5 minutes)
3. **Update environment** variables
4. **Test connection**
5. **Run examples**

The system will work exactly the same - just with a cloud database instead of local Docker!
