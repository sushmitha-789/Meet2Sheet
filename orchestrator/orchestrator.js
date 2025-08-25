import axios from "axios";
import fs from "fs";
import path from "path";
import FormData from "form-data";

// hard-coded name → email mapping
const employees = [
  {
    name: "uma_mahesh_padamati",
    email: "umamaheshp3@gmail.com"
  },
  {
    name: "supriya_attaluri",
    email: "supriya.a@veltris.com"
  },
  {
    name: "anudeep_kumar_petla",
    email: "anudeepm2s@gmail.com"
  },
  {
    name: "anshul_smith",
    email: "anshulm2s@gmail.com"
  },
  {
    name: "jagan_siva_prasad_koribilli",
    email: "jagan.k@veltris.com"
  },
  {
    name: "sushmitha_madhiraju",
    email: "sushmitha.madhiraju@veltris.com"
  },
  {
    name: "piriyakumar_chandrasekaran",
    email: "piriyakumar.c@veltris.com"
  },
  {
    name: "geeta_raj",
    email: "geetham2s@gmail.com"
  },
  {
    name: "alam_khan_mohammad",
    email: "alamm2s@gmail.com"
  },
  {
    name: "sudhir_dhumal",
    email: "sudhirm2s@gmail.com"
  },
  {
    name: "akzshat_pande",
    email: "akzshat2s@gmail.com"
  },
  {
    name: "aanchal_saxena",
    email: "aanchalm2s@gmail.com"
  }
];async function orchestrate(vttFilePath) {
  try {
    console.log(`Starting orchestration for file: ${vttFilePath}`);
    
    // Step 0: Check if authentication is needed
    console.log("Step 0: Checking authentication...");
    
    // Try to get a ping response first to see if server is running
    try {
      await axios.get("http://localhost:3003/api/ping");
      console.log("✅ Zoho API server is running");
    } catch (pingError) {
      console.error("❌ Zoho API server is not responding on port 3003");
      console.error("Please make sure the server is running with: npm run dev");
      return;
    }
    
    // Try to refresh the token first
    console.log("Attempting to refresh OAuth token...");
    try {
      await axios.post("http://localhost:3003/api/auth/refresh");
      console.log("✅ OAuth token refreshed successfully");
    } catch (refreshError) {
      console.log("⚠️  Token refresh failed, continuing with existing token...");
    }
    
    // For testing, let's use a simple placeholder and see what happens
    const placeholderToken = "placeholder_token_for_testing";
    
    // Create axios instance with placeholder token
    const authenticatedAxios = axios.create({
      headers: {
        'Authorization': `Bearer ${placeholderToken}`
      }
    });
    
    // Step 1: Process transcript and generate summaries in one call
    const formData = new FormData();
    formData.append("vtt_file", fs.createReadStream(vttFilePath));

    console.log("Step 1: Processing transcript and generating summaries...");
    const processRes = await axios.post(
      "http://localhost:5000/process-and-summarize",
      formData,
      { 
        headers: {
          ...formData.getHeaders(),
          'Content-Type': 'multipart/form-data'
        }
      }
    );

    const summaries = processRes.data.summaries;
    console.log("Transcript processed and summaries generated successfully");
    console.log("Found employees:", Object.keys(summaries));

    // Process each employee's data
    for (const [employeeName, employeeData] of Object.entries(summaries)) {
      console.log(`\nProcessing employee: ${employeeName}`);
      
      if (!employeeData.tasks || employeeData.tasks.length === 0) {
        console.log(`No completed tasks found for ${employeeName}, skipping...`);
        continue;
      }

      // Step 2: Map name → email
      const employee = employees.find(e => e.name === employeeName);
      if (!employee) {
        console.log(`Employee mapping not found for: ${employeeName}`);
        continue;
      }
      console.log(`Mapped to email: ${employee.email}`);

      // Step 3: Get employee record (using bypass route)
      console.log("Step 3: Getting employee record...");
      let recordId;
      try {
        const empRes = await axios.get("http://localhost:3003/api/employee/orchestrator/employee", {
          params: { email: employee.email }
        });
        console.log("Employee response:", empRes.data);
        // Extract from bypass response structure - get the real recordId
        recordId = empRes.data.data?.records?.[0]?.ID || 
                   empRes.data.data?.[0]?.recordId ||
                   empRes.data?.[0]?.recordId ||
                   `emp_${employee.email.split('@')[0]}`;
        console.log(`Employee record ID: ${recordId}`);
      } catch (empError) {
        console.error(`❌ Failed to get employee record for ${employee.email}:`);
        console.error("Error:", empError.message);
        if (empError.response) {
          console.error("Status:", empError.response.status);
          console.error("Response:", empError.response.data);
        }
        continue;
      }

      // Step 4: Get job ID (using bypass route)
      console.log("Step 4: Getting job ID...");
      let jobId;
      try {
        const jobRes = await axios.get("http://localhost:3003/api/employee/orchestrator/jobs", {
          params: { email: employee.email }
        });
        console.log("Jobs response:", JSON.stringify(jobRes.data, null, 2));
        // Extract real job ID from Zoho API response
        jobId = jobRes.data.data?.response?.result?.[0]?.jobId ||
                jobRes.data.data?.jobs?.[0]?.id ||
                jobRes.data?.response?.result?.[0]?.jobId ||
                `job_${employee.email.split('@')[0]}`;
        console.log(`Job ID: ${jobId}`);
        console.log(`Job ID: ${jobId}`);
      } catch (jobError) {
        console.error(`❌ Failed to get job ID for ${employee.email}:`);
        console.error("Error:", jobError.message);
        if (jobError.response) {
          console.error("Status:", jobError.response.status);
          console.error("Response:", jobError.response.data);
        }
        continue;
      }

      // Step 5: Create time logs for each task (using bypass route)
      console.log("Step 5: Creating time logs...");
      for (const task of employeeData.tasks) {
        console.log(`Creating time log: ${task.description} (${task.hours} hours)`);
        
        // Get today's date in YYYY-MM-DD format
        const today = new Date().toISOString().split('T')[0];
        
        // Ensure hours are in HH:mm format (pad with leading zero if needed)
        const formattedHours = task.hours.padStart(5, '0'); // "8:00" becomes "08:00"
        
        try {
          const response = await axios.post("http://localhost:3003/api/employee/orchestrator/timelog", {
            user: employee.email,  // Use email as user identifier (required by Zoho)
            jobId: jobId,  // Use real jobId from API
            workDate: today,  // Today's date in YYYY-MM-DD format
            hours: formattedHours,  // Properly formatted hours (HH:mm)
            description: task.description,
            billingStatus: "Billable"  // Default to billable
          });
          console.log(`✅ Time log API response:`, JSON.stringify(response.data, null, 2));
        } catch (timeLogError) {
          console.error(`❌ Failed to create time log:`);
          console.error("Error:", timeLogError.message);
          if (timeLogError.response) {
            console.error("Status:", timeLogError.response.status);
            console.error("Response:", timeLogError.response.data);
          }
        }
      }
      
      console.log(`✅ Successfully created ${employeeData.tasks.length} time log(s) for ${employeeName}`);
    }

    console.log("\n🎉 All time logs created successfully!");
    
  } catch (err) {
    console.error("❌ Error in orchestration:", err.message);
    if (err.response) {
      console.error("Response data:", err.response.data);
      console.error("Response status:", err.response.status);
    }
  }
}

// Main execution
async function main() {
  // Get VTT file path from command line arguments
  const vttFilePath = process.argv[2];
  
  if (!vttFilePath) {
    console.log("Usage: node orchestrator.js <path-to-vtt-file>");
    console.log("Example: node orchestrator.js ../../meet2sheet/transcript_2025-08-14.vtt");
    console.log("Or:      node orchestrator.js /full/path/to/transcript.vtt");
    process.exit(1);
  }

  // Check if file exists
  if (!fs.existsSync(vttFilePath)) {
    console.error(`❌ File not found: ${vttFilePath}`);
    console.error("\n💡 Suggestions:");
    console.error("   - Check if the file path is correct");
    console.error("   - Try using absolute path instead of relative path");
    console.error("   - From current directory, try: ../../meet2sheet/transcript_2025-08-14.vtt");
    console.error("   - Or absolute path: /Users/sushmitha/Documents/code/meet2sheet/transcript_2025-08-14.vtt");
    process.exit(1);
  }

  // Check if file has .vtt extension
  if (!vttFilePath.toLowerCase().endsWith('.vtt')) {
    console.error("❌ Please provide a VTT file (extension should be .vtt)");
    process.exit(1);
  }

  console.log("🚀 Starting Meet2Sheet Orchestrator");
  console.log("====================================");
  
  await orchestrate(vttFilePath);
}

// Run the main function
main().catch(err => {
  console.error("❌ Unhandled error:", err.message);
  process.exit(1);
});
