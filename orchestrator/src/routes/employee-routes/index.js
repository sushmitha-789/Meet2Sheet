import express from 'express';
import { 
    getEmployee, 
    getJobs, 
    createTimeLog, 
    getTimeSheet, 
    createTimeSheet, 
    updateTimeSheet, 
    updateTimeSheetStatus,
    createTimeLogBypass,
    getEmployeeBypass,
    getJobsBypass
} from '../../controllers/employee.controller.js';
import { authenticateToken } from '../../middleware/authentication.js';
import { validate } from '../../middleware/validate.js';
import { 
    getEmployeeSchema,
    getJobsSchema,
    createTimeLogSchema,
    getTimeSheetSchema,
    createTimeSheetSchema,
    updateTimeSheetSchema,
    updateTimeSheetStatusSchema
} from '../../validations/employee.validations.js';

const router = express.Router();

// Regular authenticated routes
router.get('/', authenticateToken, validate(getEmployeeSchema), getEmployee);

router.get('/jobs', authenticateToken, validate(getJobsSchema), getJobs);

router.post('/timelog', authenticateToken, validate(createTimeLogSchema), createTimeLog);

router.get('/timesheet', authenticateToken, validate(getTimeSheetSchema), getTimeSheet);

router.post('/timesheet', authenticateToken, validate(createTimeSheetSchema), createTimeSheet);

router.put('/timesheet', authenticateToken, validate(updateTimeSheetSchema), updateTimeSheet);

router.put('/timesheet/status', authenticateToken, validate(updateTimeSheetStatusSchema), updateTimeSheetStatus);

// Bypass routes for orchestrator (without authentication, using bypass functions)
router.get('/orchestrator/employee', validate(getEmployeeSchema), getEmployeeBypass);

router.get('/orchestrator/jobs', validate(getJobsSchema), getJobsBypass);

router.post('/orchestrator/timelog', validate(createTimeLogSchema), createTimeLogBypass);

export default router;