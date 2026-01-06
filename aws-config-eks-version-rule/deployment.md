### Deployment

**Prerequisites**: You must have setup AWS credentials in your environment

Clone repository
```
git clone https://github.com/aaitaazizi/custom-aws-config-rules-for-eks.git && cd custom-aws-config-rules-for-eks
```
Generate cloudformation template using rain
```
rain pkg aws-config-eks-version-rule/template.yaml --output aws-config-eks-version-rule/template.out.yaml 
```

Deploy
```
aws cloudformation deploy \
--template-file template.out.yaml \
--stack-name aws-config-eks-version-rule-stack \
--parameter-overrides NotificationEmail=YOUR_EMAIL  \
--region eu-west-1 \
--capabilities CAPABILITY_IAM \
--no-cli-pager
```