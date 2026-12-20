# GINO: count every breath

**Live app: <https://live.da74xyc9de2mi.amplifyapp.com>**

**The problem.** Pneumonia kills about 740,000 children under five a year (WHO, 2019). In India it causes about one in six under-five deaths. One early sign needs no equipment: breathing too fast. But counting quick, tiny movements for a full minute is hard, and few parents know the limit.

**The solution.** GINO is a phone web app in Hindi and English, for parents and ASHA workers. Enter the child's age, keep the chest inside the box and record for 60 seconds. GINO measures the chest's movement, counts each breath and compares the rate with WHO/SAANS cut-offs. It answers FAST, NOT FAST, BORDERLINE (count again) or INCONCLUSIVE. An ASHA worker can correct the count.

**On AWS.** The phone uploads to S3 with a presigned link. A Lambda container counts the breaths with OpenCV, DynamoDB stores the result, and SNS email and web push alert the family if breathing is fast at home. Each video is deleted after counting.

**Results, honestly.** Our first locked version was accurate on two held-out sleeping babies (average error 0.27 breaths per minute) but called 20 of 84 fast-breathing children in Bangladesh clinics NOT FAST. It was following slower movements elsewhere. The new version counts only inside the chest box. At a hospital held out from its development, misses fell from 10 to 3 of 42, with no false FAST. It still gave no answer for 23 of the 42. Counting every child there, sensitivity is 38% and specificity 73%; on answered videos only, 84% and 97%. [SIRGLab's model](https://github.com/SIRGLab/paediatric-respiratory-video-analysis) reports 88% and 97% on all children. It was trained on this dataset; GINO has no trained model.

**Safety.** GINO never diagnoses. NOT FAST is shown in neutral grey, with the words "This does not mean the child is well." Danger signs appear with every result.

**Next.** Testing with ASHA workers and parents in India, with ethical approval; finding the chest automatically; and secure sign-in.
