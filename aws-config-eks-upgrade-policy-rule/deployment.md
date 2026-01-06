### Deployment

**Prerequisites**: You must have setup AWS credentials in your environment

Clone repository
```
git clone https://github.com/aaitaazizi/custom-aws-config-rules-for-eks.git && cd custom-aws-config-rules-for-eks
```
Generate cloudformation template using rain
```
rain pkg aws-config-eks-upgrade-policy-rule/template.yaml --output aws-config-eks-upgrade-policy-rule/template.out.yaml 
```

Deploy
```
aws cloudformation deploy \
--template-file template.out.yaml \
--stack-name aws-config-eks-upgrade-policy-rule-stack \
--region eu-west-1 \
--no-cli-pager
```