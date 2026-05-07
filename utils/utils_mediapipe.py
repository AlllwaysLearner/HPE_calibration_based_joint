###############################################################################
### Wrapper for Google MediaPipe face, hand, body, holistic, object pose estimation
### and selfie segmentation
### https://github.com/google/mediapipe
###############################################################################

import cv2
import numpy as np
import mediapipe as mp


# Define default camera intrinsic
img_width  = 640
img_height = 480
intrin_default = {
    'fx': img_width*0.9, # Approx 0.7w < f < w https://www.learnopencv.com/approximate-focal-length-for-webcams-and-cell-phone-cameras/
    'fy': img_width*0.9,
    'cx': img_width*0.5, # Approx center of image
    'cy': img_height*0.5,
    'width': img_width,
    'height': img_height,
}


class MediaPipeBody:
    def __init__(self, static_image_mode=True, model_complexity=1,
        enable_segmentation=True, intrin=None):
        if intrin is None:
            self.intrin = intrin_default
        else:
            self.intrin = intrin

        self.enable_segmentation = enable_segmentation

        # Access MediaPipe Solutions Python API
        mp_body = mp.solutions.pose


        self.pipe = mp_body.Pose(
            static_image_mode=static_image_mode,
            model_complexity=model_complexity,
            smooth_landmarks=True,
            enable_segmentation=enable_segmentation,
            smooth_segmentation=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5)

        # Define body parameter
        self.param = {
                'detect'  : False, # Boolean to indicate whether a person is detected
                'keypt'   : np.zeros((33,2)), # 2D keypt in image coordinate (pixel)
                'joint'   : np.zeros((33,3)), # 3D joint in real world coordinate (m)
                'visible' : np.zeros(33),     # Visibility: Likelihood [0,1] of being visible (present and not occluded) in the image
                'rvec'    : np.zeros(3),           # Global rotation vector Note: this term is only used for solvepnp initialization
                'tvec'    : np.asarray([0,0,1.0]), # Global translation vector (m) Note: Init z direc to some +ve dist (i.e. in front of camera), to prevent solvepnp from wrongly estimating z as -ve
                'mask'    : None, # Binary segmentation mask 0:Backgnd, 1:Human
                'fps'     : -1, # Frame per sec
            }


    def result_to_param(self, result, img):
        # Convert mediapipe result to my own param
        img_height, img_width, _ = img.shape

        if result.pose_landmarks is None:
            self.param['detect'] = False
        else:
            self.param['detect'] = True

            # Loop through landmark of body
            for j, lm in enumerate(result.pose_landmarks.landmark):
                self.param['keypt'][j,0] = lm.x * img_width  # Convert normalized coor to pixel [0,1] -> [0,width]
                self.param['keypt'][j,1] = lm.y * img_height # Convert normalized coor to pixel [0,1] -> [0,height]
                # Note: lm.z is ignored refer to pose_world_landmarks for 3D coordinated

                self.param['visible'][j] = lm.visibility

            # Loop through estimated real world 3D coordinates in meters origin at center between hips
            for j, lm in enumerate(result.pose_world_landmarks.landmark):
                self.param['joint'][j,0] = lm.x
                self.param['joint'][j,1] = lm.y
                self.param['joint'][j,2] = lm.z

            # Segmentation mask
            if self.enable_segmentation:
                self.param['mask'] = result.segmentation_mask

            # Convert 3D joint to camera coordinate
            self.convert_body_joint_to_camera_coor(self.param, self.intrin)

        return self.param


    def convert_body_joint_to_camera_coor(self, param, intrin, scale_body=False, use_solvepnp=True):
        # MediaPipe version 0.8.6 onwards:
        # Given real-world 3D joint centered at hip joint -> J_origin
        # To estimate the 3D joint in camera coordinate   -> J_camera = J_origin + tvec,
        # We need to find the unknown translation vector  -> tvec = [tx,ty,tz]
        # Such that when J_camera is projected to the 2D image plane
        # It matches the 2D keypoint locations

        # Let's choose 4 keypoints (left/right shoulder/hip)
        # Since they are more stable as compared to the limbs
        # Each keypoints will form 2 eq, in total we have 8 eq 3 unknowns
        # Since the equations are linear wrt [tx,ty,tz]
        # We can solve the unknowns using linear algebra A.x = b, where x = [tx,ty,tz]

        # Consider a single keypoint (pixel x) and joint (X,Y,Z)
        # Using the perspective projection eq:
        # (x - cx)/fx = (X + tx) / (Z + tz)
        # Similarly for pixel y:
        # (y - cy)/fy = (Y + ty) / (Z + tz)
        # Rearranging the above linear equations by keeping constants to the right hand side:
        # fx.tx - (x - cx).tz = -fx.X + (x - cx).Z
        # fy.ty - (y - cy).tz = -fy.Y + (y - cy).Z
        # Therefore, we can factor out the unknowns and form a matrix eq:
        # [fx  0 (x - cx)][tx]   [-fx.X + (x - cx).Z]
        # [ 0 fy (y - cy)][ty] = [-fy.Y + (y - cy).Z]
        #                 [tz]

        # Scale body joint
        if scale_body:
            self.scale_body_joint(param)

        # idx = [11,12,23,24] # Index of left/right shoulder/hip
        idx = [i for i in range(33)] # Use all landmarks

        if use_solvepnp:
            # Method 1: OpenCV solvePnP
            fx, fy = intrin['fx'], intrin['fy']
            cx, cy = intrin['cx'], intrin['cy']
            intrin_mat = np.asarray([[fx,0,cx],[0,fy,cy],[0,0,1]])
            dist_coeff = np.zeros(4)

            ret, param['rvec'], param['tvec'] = cv2.solvePnP(
                param['joint'][idx], param['keypt'][idx],
                intrin_mat, dist_coeff, param['rvec'], param['tvec'],
                useExtrinsicGuess=True)
            # Add tvec to all joints
            param['joint'] += param['tvec']

        else:
            # Method 2:
            A = np.zeros((len(idx),2,3))
            b = np.zeros((len(idx),2))

            A[:,0,0] = intrin['fx']
            A[:,1,1] = intrin['fy']
            A[:,0,2] = -(param['keypt'][idx,0] - intrin['cx'])
            A[:,1,2] = -(param['keypt'][idx,1] - intrin['cy'])

            b[:,0] = -intrin['fx'] * param['joint'][idx,0] \
                     + (param['keypt'][idx,0] - intrin['cx']) * param['joint'][idx,2]
            b[:,1] = -intrin['fy'] * param['joint'][idx,1] \
                     + (param['keypt'][idx,1] - intrin['cy']) * param['joint'][idx,2]

            A = A.reshape(-1,3) # [8,3]
            b = b.flatten() # [8]

            # Use the normal equation AT.A.x = AT.b to minimize the sum of the sq diff btw left and right sides
            x = np.linalg.solve(A.T @ A, A.T @ b)
            # Add tvec to all joints
            param['joint'] += x


    def scale_body_joint(self, param):
        # TODO: Try normalize body joint using spherical coor
        # Something like Pose Locality Constrained Representation for 3D Human Pose Reconstruction
        # Section onPose Data Normalization
        # https://cse.sc.edu/~fan23/doc/plcr_eccv2014.pdf
        # Convert cartesian to spherical
        # Convert spherical to cartesian

        # Desired body dimension in meter
        # Adapted from https://www.researchgate.net/figure/Dimensions-of-average-male-human-being-23_fig1_283532449
        hip     = 0.14 # Width
        trunk   = 0.51 # Length from hip to shoulder
        arm     = 0.30 # Length
        forearm = 0.27 # Length
        thigh   = 0.46 # Length
        leg     = 0.45 # Length

        # Compute estimated body dimension
        hip_        = np.linalg.norm(param['joint'][23] - param['joint'][24])
        trunk_left  = np.linalg.norm(param['joint'][11] - param['joint'][23])
        trunk_right = np.linalg.norm(param['joint'][12] - param['joint'][24])

        arm_left     = np.linalg.norm(param['joint'][11] - param['joint'][13])
        forearm_left = np.linalg.norm(param['joint'][13] - param['joint'][15])
        thigh_left   = np.linalg.norm(param['joint'][23] - param['joint'][25])
        leg_left     = np.linalg.norm(param['joint'][25] - param['joint'][27])

        arm_right     = np.linalg.norm(param['joint'][12] - param['joint'][14])
        forearm_right = np.linalg.norm(param['joint'][14] - param['joint'][16])
        thigh_right   = np.linalg.norm(param['joint'][24] - param['joint'][26])
        leg_right     = np.linalg.norm(param['joint'][26] - param['joint'][28])

        # Perform scaling of estimated body joint to match desired dimension
        joint = np.zeros_like(param['joint']) # Temp storage for joint
        joint[[23,24]] = param['joint'][[23,24]] * hip / hip_
        joint[11] = param['joint'][11] * trunk / trunk_left
        joint[12] = param['joint'][12] * trunk / trunk_right

        def scale_limb(param, idx1, idx2, len1, len2):
            j1 = param['joint'][idx1]
            j2 = param['joint'][idx2]
            return (j2 - j1) * len1 / len2

        joint[13] = joint[11] + scale_limb(param, 11, 13, arm, arm_left)
        joint[14] = joint[12] + scale_limb(param, 12, 14, arm, arm_right)
        joint[15] = joint[13] + scale_limb(param, 13, 15, forearm, forearm_left)
        joint[16] = joint[14] + scale_limb(param, 14, 16, forearm, forearm_right)

        joint[25] = joint[23] + scale_limb(param, 23, 25, thigh, thigh_left)
        joint[26] = joint[24] + scale_limb(param, 24, 26, thigh, thigh_right)
        joint[27] = joint[25] + scale_limb(param, 25, 27, leg, leg_left)
        joint[28] = joint[26] + scale_limb(param, 26, 28, leg, leg_right)

        # Ignore scaling of hand and feet joint
        # simply translate to new wrist and ankle joint
        joint[[17,19,21]] = param['joint'][[17,19,21]] - param['joint'][15] + joint[15]
        joint[[18,20,22]] = param['joint'][[18,20,22]] - param['joint'][16] + joint[16]
        joint[[29,31]] = param['joint'][[29,31]] - param['joint'][27] + joint[27]
        joint[[30,32]] = param['joint'][[30,32]] - param['joint'][28] + joint[28]

        param['joint'][11:] = joint[11:] # Note: Ignore scaling of face joints


    def forward(self, img):
        # Preprocess image
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

        # Extract result
        result = self.pipe.process(img)

        # Convert result to my own param
        param = self.result_to_param(result, img)

        return param


class MediaPipeSeg:
    def __init__(self, model_selection=0):
        # Access MediaPipe Solutions Python API
        mp_seg = mp.solutions.selfie_segmentation

        # Initialize MediaPipe Selfie Segmentation
        # model_selection:
        #   An integer index 0 or 1. 
        #   Use 0 to select the general model
        #   Use 1 to select the landscape model 
        
        self.pipe = mp_seg.SelfieSegmentation(
            model_selection=model_selection)


    def forward(self, img):
        # Preprocess image
        # img = cv2.flip(img, 1) # Flip image for 3rd person view
        # img = cv2.resize(img, None, fx=0.5, fy=0.5)
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

        # Perform segmentation
        img.flags.writeable = False # To improve performance, optionally mark image as not writeable to pass by reference
        result = self.pipe.process(img)
        img.flags.writeable = True

        # Convert imput image back to original color
        img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)

        # Extract segmentation mask
        msk = result.segmentation_mask # [h,w] float32 range from 0 to 1
        msk = cv2.bilateralFilter(msk, 9, 75, 75) # Apply bilateral filter to smooth the low res mask
        msk = np.stack((msk,) * 3, axis=-1) > 0.1 # Convert those pixel>thres to boolean

        # Create background image
        bg_img = cv2.GaussianBlur(img,(55,55),0) # Blurred input image
        # bg_img = np.zeros(img.shape, dtype=np.uint8) # Black background
        
        # Overlay segmentated img on background image
        out = np.where(msk, img, bg_img)

        return out
