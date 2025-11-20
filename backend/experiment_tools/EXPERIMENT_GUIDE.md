# A/B Testing Experiment Guide

Complete guide for creating and managing experiments in the AI-powered A/B testing system.

## Quick Start

```bash
# Create your first experiment interactively
python create_experiment.py interactive

# Quick test (fastest way)
python create_experiment.py quick --name "My Test" --description "Testing buttons"

# Use template (most flexible)
python create_experiment.py json --file experiment_templates/simple_ab_test.json

# List all experiments
python create_experiment.py list
```

## Available Tools

### **Core Scripts**

- **`create_experiment.py`** - Main experiment creation CLI
- **`validate_experiments.py`** - Validate configurations

### **Templates** (`experiment_templates/`)

- **`simple_ab_test.json`** - Basic 2-variant test
- **`cta_optimization.json`** - 3-variant CTA testing
- **`seasonal_campaign.json`** - 4-variant seasonal test

## Experiment Structure

### **Required Fields**

```json
{
  "name": "Descriptive experiment name",
  "description": "What you're testing and why",
  "goal": "increase_conversions",
  "hypothesis": "Specific prediction with expected % impact",
  "variants": [
    {
      "variant_id": "A",
      "name": "Control",
      "description": "Current version",
      "is_control": true
    },
    {
      "variant_id": "B",
      "name": "Test",
      "description": "New version to test",
      "config": {
        "style_theme": "bold",
        "messaging_tone": "urgent"
      }
    }
  ]
}
```

### **Available Goals**

- `increase_conversions` - More purchases/signups
- `increase_engagement` - More user interaction
- `reduce_bounce_rate` - Keep users on site
- `increase_aov` - Higher order values
- `improve_ux` - Better user experience

### **AI Themes & Tones**

**Style Themes:** `minimal`, `bold`, `urgent`, `calm`, `premium`, `friendly`
**Messaging Tones:** `neutral`, `urgent`, `friendly`, `professional`, `casual`, `persuasive`

## Commands Reference

### **Create Experiments**

```bash
# Interactive (best for beginners)
python create_experiment.py interactive

# Quick test (fastest)
python create_experiment.py quick --name "Test" --description "Description"

# From JSON (most flexible)
python create_experiment.py json --file my_experiment.json
python create_experiment.py json -f my_experiment.json

# Generate samples
python create_experiment.py samples
```

### **Manage Experiments**

```bash
# List all experiments
python create_experiment.py list

# Get experiment details
python create_experiment.py get --id exp-12345678

# Create from directory
python batch_create_experiments.py directory ./experiments/
```

### **Validation**

```bash
# Validate JSON file
python validate_experiments.py file my_experiment.json

# Validate directory
python validate_experiments.py directory ./experiments/

# Validate database experiments
python validate_experiments.py database
```

## Data Flow

```
Business Intent → CLI/JSON → Repository → DynamoDB → AI Enhancement → Live Experiment
```

1. **Define** business goals and hypothesis
2. **Create** experiment via CLI or JSON
3. **Store** in DynamoDB via repository
4. **Enhance** with AI-generated UI details
5. **Serve** personalized variants to users
6. **Learn** from performance data

## Workflow Examples

### **Simple A/B Test**

```bash
# 1. Create experiment
python create_experiment.py interactive
# Follow prompts: name, goal, hypothesis, 2 variants

# 2. Verify creation
python create_experiment.py list

# 3. Start via API (change status to 'active')
curl -X PUT /api/v1/experiments/exp-12345678/status -d '{"status":"active"}'
```

### **Template-Based Creation**

```bash
# 1. Copy template
cp experiment_templates/cta_optimization.json my_cta_test.json

# 2. Customize (edit JSON file)
# 3. Validate
python validate_experiments.py file my_cta_test.json

# 4. Create
python create_experiment.py json --file my_cta_test.json
```

## API Endpoints

### **Experiment Management**

```http
POST /api/v1/experiments          # Create experiment
GET  /api/v1/experiments          # List experiments
GET  /api/v1/experiments/{id}     # Get experiment
PUT  /api/v1/experiments/{id}/status  # Update status
```

## Best Practices

### **Naming**

- Descriptive: "Holiday CTA Test" not "Test 1"
- Include what you're testing
- Add dates for seasonal tests

### **Hypothesis**

- Be specific: "Will increase conversions by 15%"
- Include reasoning: "because urgency creates FOMO"
- Make it measurable

### **Variants**

- Start simple: use themes/tones, not custom overrides
- Test one thing at a time
- Let AI handle UI details

### **Traffic**

- Equal splits for most tests: 50/50
- Unequal for faster results: 40/60 if confident
- Save control traffic: 30/70 if control is proven

## Future UI Integration

These CLI tools create the same data structure the future UI will use:

- All experiments work with future UI
- JSON templates can be imported
- No migration needed
- Same validation rules
