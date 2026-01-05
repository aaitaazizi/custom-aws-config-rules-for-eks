import boto3
import json
import logging
import os
import urllib.request
import urllib.error

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

def save_compliance_result(evaluations, token):
    config_client = boto3.client('config')
    response = config_client.put_evaluations(
        Evaluations=evaluations,
        ResultToken=token,
        TestMode=False
    )
    logger.info(f"Save evaluation results->{response}")

def is_applicable(configurationItem, event):
    status = configurationItem['configurationItemStatus']
    eventLeftScope = event['eventLeftScope']
    if status == 'ResourceDeleted':
        print("Resource Deleted, setting Compliance Status to NOT_APPLICABLE.")
    return (status == 'OK' or status == 'ResourceDiscovered') and not eventLeftScope

def send_notification(resource_id, account_id, rule_name):
    topic_arn = os.environ['SNS_TOPIC_ARN']
    message_body = f'resource {resource_id} in account {account_id} is not compliant with AWS Config rule of {rule_name}'
    message_subject = 'AWS Config Rule Notification'

    sns_client = boto3.client('sns')
    response = sns_client.publish(
        TopicArn=topic_arn,
        Message=message_body,
        Subject=message_subject
    )
    message_id = response['MessageId']
    logger.info(f'SNS topic message is published {message_id}')

def is_compliant(configurationItem):
    logger.info(f"Resource to be evaluated->{configurationItem}")
    
    try:
        # Extract EKS version from the configuration
        eks_version = configurationItem['configuration'].get('version')
        
        if not eks_version:
            logger.warning("EKS version not found in configuration")
            return False
        
        logger.info(f"Checking EKS version: {eks_version}")
        
        # Call endoflife.date API to get all versions
        api_url = "https://endoflife.date/api/v1/products/amazon-eks"
        
        try:
            with urllib.request.urlopen(api_url, timeout=10) as response:
                if response.status == 200:
                    api_response = json.loads(response.read().decode('utf-8'))
                    versions_data = api_response.get('result', {}).get('releases', [])
                    
                    # Search for the matching version in the results
                    for version in versions_data:
                        if version.get('name') == eks_version:
                            is_eol = version.get('isEol', False)
                            logger.info(f"EKS version {eks_version} EOL status: {is_eol}")
                            
                            # Compliant if version is NOT EOL
                            return not is_eol
                    
                    # Version not found in the list
                    logger.warning(f"EKS version {eks_version} not found in endoflife.date database")
                    return False
                    
        except urllib.error.HTTPError as e:
            logger.error(f"Failed to fetch EOL data. Status code: {e.code}")
            # Default to non-compliant if API call fails
            return False
        except urllib.error.URLError as e:
            logger.error(f"URL error while fetching EOL data: {str(e)}")
            return False
            
    except Exception as e:
        logger.error(f"Error checking EKS version compliance: {str(e)}")
        return False

def lambda_handler(event, context):
    logger.info(event)

    invoking_event = json.loads(event['invokingEvent'])
    configuration_item = invoking_event['configurationItem']

    if not is_applicable(configuration_item, event):
        compliance_status = 'NOT_APPLICABLE'
    elif is_compliant(configuration_item):
        compliance_status = 'COMPLIANT'
    else:
        compliance_status = 'NON_COMPLIANT'

    evaluations = [
        {
            'ComplianceResourceType': configuration_item['resourceType'],
            'ComplianceResourceId': configuration_item['resourceId'],
            'ComplianceType': compliance_status,
            'OrderingTimestamp': configuration_item['configurationItemCaptureTime']
        }
    ]
    save_compliance_result(evaluations, event['resultToken'])

    if compliance_status == 'NON_COMPLIANT':
        send_notification(
            resource_id=configuration_item['resourceId'],
            account_id=configuration_item['awsAccountId'],
            rule_name=event['configRuleName']
        )