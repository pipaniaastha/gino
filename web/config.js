// Address of the backend: the ApiUrl output of the SAM stack when the page is served by AWS Amplify.
// Empty means "the server that served this page" (scripts/dev_server.py), used on a laptop.
const AWS_API = "https://il3y3wkve24ogmijoiasp3cre40wnflk.lambda-url.ap-south-1.on.aws";
export const API_BASE = location.hostname.endsWith(".amplifyapp.com") ? AWS_API : "";
