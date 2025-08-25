import express from 'express';
import { authenticate, oauthCallback, getCurrentToken, refreshAccessToken} from '../../controllers/auth.controller.js';

const router = express.Router();

router.get('/', authenticate);
router.get('/callback', oauthCallback);
router.get('/token', getCurrentToken);
router.post('/refresh', async (req, res) => {
  try {
    const newToken = await refreshAccessToken();
    res.json({
      success: true,
      message: "Token refreshed successfully",
      accessToken: newToken
    });
  } catch (error) {
    res.status(401).json({
      success: false,
      message: error.message
    });
  }
});

export default router;